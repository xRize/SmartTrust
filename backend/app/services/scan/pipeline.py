import asyncio
import json
import logging
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.heuristics.engine import run_heuristics
from app.services.cache import CacheBackend, get_url_hash
from app.db.models.scan import ScanRecord, VerdictReason, AIReport
from app.schemas.scan import VerdictResponse, ReasonDTO, AIReportDTO
from app.services.threat_intel.providers import GoogleSafeBrowsingProvider, VirusTotalProvider
from app.services.ai.ollama import OllamaProvider
from app.services.ai.openai_compat import OpenAICompatibleProvider
from app.services.ai.pii import strip_pii
from app.services.billing.mock import MockBillingProvider
from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.core.notifications import manager

class ScanPipeline:
    def __init__(self, cache: CacheBackend, db: AsyncSession):
        self.cache = cache
        self.db = db
        self.settings = get_settings()
        self.logger = logging.getLogger(__name__)

    async def scan_url(self, url: str, user_id: str | None = None, context_text: str | None = None, backlink: str | None = None, mode_override: str | None = None, model_override: str | None = None, num_ctx: int | None = None, wait_for_ai: bool = False) -> VerdictResponse:
        self.logger.info(f"Scanning URL: {url} (user_id={user_id}, wait_for_ai={wait_for_ai}, backlink={backlink})")
        url_hash = get_url_hash(url)
        context_hash = get_url_hash((context_text or "") + (backlink or ""))
        cache_key = f"verdict:{url_hash}:{context_hash}"
        
        # 1. Check Cache
        cached_data = await self.cache.get(cache_key)
        if cached_data:
            data = json.loads(cached_data)
            
            # Recheck if it's a failed AI analysis and user requested it
            is_failed_ai = False
            if wait_for_ai:
                ai_status = data.get("ai_status")
                score = data.get("score", 0)
                report_text = (data.get("ai_report") or {}).get("report_text", "").lower()
                
                if ai_status == "failed" or (score == 0 and data.get("tier_used") == "ai") or "failed" in report_text:
                    is_failed_ai = True
                    self.logger.info(f"Cache hit for {url} but AI analysis failed/zeroed. Rechecking as requested.")

            if not is_failed_ai:
                data["cached"] = True
                return VerdictResponse(**data)

        # 1b. Cache Search (DB)
        from sqlalchemy import select, and_
        from sqlalchemy.orm import selectinload
        
        db_stmt = select(ScanRecord).where(
            and_(
                ScanRecord.url_hash == url_hash,
                ScanRecord.backlink == backlink,
                ScanRecord.context_text == context_text
            )
        ).options(
            selectinload(ScanRecord.reasons),
            selectinload(ScanRecord.ai_reports)
        ).order_by(ScanRecord.created_at.desc()).limit(1)
        
        db_res = await self.db.execute(db_stmt)
        past_record = db_res.scalar_one_or_none()
        
        if past_record:
            # Check if this record is "good enough" for our needs.
            # If we are waiting for AI, we need a record that already has an AI report.
            has_ai = len(past_record.ai_reports) > 0
            
            # Decide if we can use this record
            can_use = True
            if wait_for_ai:
                if not has_ai:
                    can_use = False
                else:
                    # Check if it's a failed AI analysis (score 0 or "failed" in report)
                    rep = past_record.ai_reports[0]
                    report_text = rep.report_text.lower()
                    if (past_record.score == 0 and past_record.tier_used == "ai") or "failed" in report_text:
                        can_use = False
                        self.logger.info(f"DB record found for {url} but AI analysis failed/zeroed. Rechecking.")
            
            if can_use:
                self.logger.info(f"Cache hit from DB for {url}")
                risk_color, threat_level = VerdictResponse.get_risk_metadata(past_record.verdict, past_record.score)
                ai_report_obj = None
                if past_record.ai_reports:
                    rep = past_record.ai_reports[0]
                    ai_report_obj = AIReportDTO(
                        report_text=rep.report_text,
                        relevancy_score=rep.relevancy_score,
                        validity_score=rep.validity_score,
                        heuristics_score=rep.heuristics_score
                    )
                    
                response = VerdictResponse(
                    url=past_record.url,
                    url_hash=past_record.url_hash,
                    backlink=past_record.backlink,
                    verdict=past_record.verdict,
                    score=past_record.score,
                    reasons=[
                        ReasonDTO(
                            source=r.source,
                            code=r.code,
                            message_i18n_key=r.message_i18n_key,
                            severity=r.severity,
                            detail=r.detail
                        ) for r in past_record.reasons
                    ],
                    ai_available=(past_record.tier_used == "ai"),
                    cached=True,
                    tier_used=past_record.tier_used,
                    resolved_url=past_record.url,
                    timestamp=past_record.created_at,
                    risk_color=risk_color,
                    threat_level=threat_level,
                    ai_status="completed",
                    ai_report=ai_report_obj
                )
                await self.cache.set(cache_key, response.model_dump_json(), expire=86400)
                return response
            else:
                self.logger.info(f"DB record found for {url} but missing AI report. Continuing scan.")

        # 2. Get User Tier
        tier = "free"
        if user_id:
            billing = MockBillingProvider(self.db)
            tier = await billing.get_user_tier(user_id)

        # 3. Run Tier 1: Heuristics (Always)
        h_result = await run_heuristics(url)
        
        verdict = h_result.verdict
        score = h_result.score
        reasons = [
            ReasonDTO(
                source="heuristics",
                code=r.code,
                message_i18n_key=r.message_i18n_key,
                severity=r.severity
            ) for r in h_result.reasons
        ]
        tier_used = "heuristics"
        ai_report_obj = None
        ai_status = "completed"

        # 4. Run Tier 2 & 3 (Publicly available now)
        if True: # tier in ["trial", "premium"] or True
            # Tier 2: External Intel (Parallel)
            gsb = GoogleSafeBrowsingProvider(self.settings.gsb_api_key)
            vt = VirusTotalProvider(self.settings.virustotal_api_key)
            
            intel_results = await asyncio.gather(
                gsb.check_url(url),
                vt.check_url(url)
            )
            
            for hit in intel_results:
                if hit:
                    reasons.append(ReasonDTO(
                        source=hit.source,
                        code=hit.code,
                        message_i18n_key=hit.message_i18n_key,
                        severity=hit.severity
                    ))
                    # Update verdict if more severe
                    if hit.verdict == "DANGEROUS":
                        verdict = "DANGEROUS"
                        score = max(score, 90)
                    elif hit.verdict == "SUSPICIOUS" and verdict != "DANGEROUS":
                        verdict = "SUSPICIOUS"
                        score = max(score, 50)
                    tier_used = "intel"

            # Tier 3: AI Verdict
            # We run AI if the URL is not already DANGEROUS, 
            # OR if the user is premium (they expect an AI report regardless of the verdict).
            if verdict != "DANGEROUS" or tier == "premium":
                if wait_for_ai:
                    # PII Stripping
                    safe_context = strip_pii(context_text) if context_text else None
                    
                    # Choose AI Provider
                    # mode_override can come from request or user setting
                    ai_mode = mode_override or "local"
                    ai_model = model_override or (self.settings.ollama_model if ai_mode == "local" else self.settings.openai_model)
                    self.logger.info(f"Using AI Mode: {ai_mode}, Model: {ai_model}")
                    
                    if ai_mode == "local":
                        ai_provider = OllamaProvider(self.settings.ollama_base_url, ai_model)
                    else:
                        ai_provider = OpenAICompatibleProvider(
                            self.settings.openai_base_url, 
                            self.settings.openai_api_key or "", 
                            ai_model
                        )
                    
                    ai_verdict = await ai_provider.classify(url, context=safe_context, backlink=backlink, num_ctx=num_ctx or 4096)
                    self.logger.info(f"AI Verdict: {ai_verdict.verdict}, Confidence: {ai_verdict.confidence}")
                    
                    if ai_verdict.brief_report:
                        ai_report_obj = AIReportDTO(
                            report_text=ai_verdict.brief_report,
                            relevancy_score=ai_verdict.relevancy,
                            validity_score=ai_verdict.validity,
                            heuristics_score=ai_verdict.heuristics_score
                        )
                    
                    # Always add AI result as a reason if it's not SAFE or if it failed
                    if ai_verdict.verdict != "SAFE" or "failed" in ai_verdict.rationale.lower():
                        reasons.append(ReasonDTO(
                            source="ai",
                            code="ai_verdict",
                            message_i18n_key="reason_ai_verdict",
                            severity="danger" if ai_verdict.verdict == "DANGEROUS" else ("warn" if ai_verdict.verdict == "SUSPICIOUS" else "info"),
                            detail=ai_verdict.rationale
                        ))
                        
                        if "failed" in ai_verdict.rationale.lower():
                            ai_status = "failed"
                        else:
                            if ai_verdict.verdict == "DANGEROUS":
                                verdict = "DANGEROUS"
                                score = max(score, 85)
                            elif ai_verdict.verdict == "SUSPICIOUS" and verdict != "DANGEROUS":
                                verdict = "SUSPICIOUS"
                                score = max(score, 60)
                            tier_used = "ai"
                else:
                    ai_status = "pending"
                    asyncio.create_task(self._run_ai_background(url, user_id, context_text, backlink, mode_override, model_override, num_ctx))

        # Prepare response
        risk_color, threat_level = VerdictResponse.get_risk_metadata(verdict, score)
        response = VerdictResponse(
            url=url,
            url_hash=url_hash,
            backlink=backlink,
            verdict=verdict,
            score=score,
            reasons=reasons,
            ai_available=True,
            cached=False,
            tier_used=tier_used,
            resolved_url=h_result.expanded_url,
            timestamp=datetime.now(timezone.utc),
            risk_color=risk_color,
            threat_level=threat_level,
            ai_status=ai_status,
            ai_report=ai_report_obj
        )

        # 5. Save to DB
        scan_id = uuid4()
        scan_record = ScanRecord(
            id=str(scan_id),
            user_id=user_id,
            url_hash=url_hash,
            url=url,
            backlink=backlink,
            context_text=context_text,
            verdict=verdict,
            score=score,
            tier_used=tier_used,
            created_at=datetime.now(timezone.utc)
        )
        self.db.add(scan_record)
        
        for r in reasons:
            reason = VerdictReason(
                scan_id=str(scan_id),
                source=r.source,
                code=r.code,
                message_i18n_key=r.message_i18n_key,
                severity=r.severity,
                detail=r.detail
            )
            self.db.add(reason)
            
        if ai_report_obj:
            ai_report_record = AIReport(
                scan_id=str(scan_id),
                url=url,
                report_text=ai_report_obj.report_text,
                relevancy_score=ai_report_obj.relevancy_score,
                validity_score=ai_report_obj.validity_score,
                heuristics_score=ai_report_obj.heuristics_score
            )
            self.db.add(ai_report_record)
            
        await self.db.commit()

        # 6. Cache the result (24h)
        await self.cache.set(
            cache_key, 
            response.model_dump_json(), 
            expire=86400
        )

        # 7. Broadcast update (Live Updating)
        await manager.broadcast({
            "type": "SCAN_COMPLETE",
            "url": url,
            "url_hash": url_hash,
            "verdict": response.model_dump()
        })

        return response

    async def _run_ai_background(self, url: str, user_id: str | None, context_text: str | None, backlink: str | None, mode_override: str | None, model_override: str | None, num_ctx: int | None):
        """Task to run AI analysis in background and update cache/DB."""
        try:
            async with AsyncSessionLocal() as session:
                pipeline = ScanPipeline(self.cache, session)
                # Call scan_url with wait_for_ai=True to perform the full scan and cache it
                await pipeline.scan_url(
                    url, 
                    user_id=user_id, 
                    context_text=context_text, 
                    backlink=backlink,
                    mode_override=mode_override, 
                    model_override=model_override, 
                    num_ctx=num_ctx, 
                    wait_for_ai=True
                )
        except Exception as e:
            self.logger.error(f"Background AI scan failed for {url}: {e}")

    async def scan_batch(self, urls: list[str], user_id: str | None = None, backlink: str | None = None, mode_override: str | None = None, model_override: str | None = None, num_agents: int = 1, num_ctx: int | None = None) -> list[VerdictResponse]:
        """Scan multiple URLs in parallel with a concurrency limit (agents)."""
        self.logger.info(f"Batch scanning {len(urls)} URLs with {num_agents} agents")
        semaphore = asyncio.Semaphore(num_agents)
        
        async def limited_scan(url: str):
            async with semaphore:
                # To ensure thread/task safety with the database, we use a fresh session for parallel scans
                async with AsyncSessionLocal() as session:
                    # Create a temporary pipeline for this specific URL scan
                    pipeline = ScanPipeline(self.cache, session)
                    return await pipeline.scan_url(
                        url, 
                        user_id=user_id, 
                        backlink=backlink,
                        mode_override=mode_override, 
                        model_override=model_override,
                        num_ctx=num_ctx
                    )
        
        tasks = [limited_scan(url) for url in urls]
        return list(await asyncio.gather(*tasks))
