from __future__ import annotations

import re

from reselling_core.domain.constants import REJECT_TERMS
from reselling_core.domain.schemas import MatchResult


class RuleBasedMatcher:
    """Deterministic parser for V1 product-family and comparable matching."""

    parser_version = "rules-v1"

    def match(self, title: str, description: str | None = None, condition: str | None = None) -> MatchResult:
        text = self._clean(" ".join(part for part in [title, description or "", condition or ""] if part))
        reasons: list[str] = []
        attributes: dict[str, object] = {}

        rejected_terms = sorted(term for term in REJECT_TERMS if term in text)
        if rejected_terms:
            reasons.append(f"Rejected by term(s): {', '.join(rejected_terms)}")

        family, variant, family_reasons = self._family_and_variant(text)
        reasons.extend(family_reasons)

        condition_band = self._condition_band(text, condition)
        reasons.append(f"Condition band: {condition_band}")

        included_accessories = self._accessories(text)
        bundle_flags = self._bundle_flags(text)
        is_bundle = bool(bundle_flags)
        if included_accessories:
            reasons.append(f"Accessories detected: {', '.join(included_accessories)}")
        if bundle_flags:
            reasons.append(f"Bundle flags: {', '.join(bundle_flags)}")

        confidence = 0.25
        if family:
            confidence += 0.35
        if variant:
            confidence += 0.15
        if condition_band != "unknown":
            confidence += 0.1
        if rejected_terms:
            confidence -= 0.45
        if is_bundle:
            confidence -= 0.1

        confidence = max(0.0, min(1.0, confidence))
        attributes.update(
            {
                "parser_version": self.parser_version,
                "controller_count": self._controller_count(text),
                "boxed": any(term in text for term in ["boxed", "box", "in scatola", "con scatola"]),
            }
        )

        return MatchResult(
            product_family=family,
            variant=variant,
            condition_band=condition_band,
            is_rejected=bool(rejected_terms) or family is None,
            is_bundle=is_bundle,
            bundle_flags=bundle_flags,
            included_accessories=included_accessories,
            confidence_score=round(confidence, 4),
            reasons=reasons,
            attributes=attributes,
        )

    def _family_and_variant(self, text: str) -> tuple[str | None, str | None, list[str]]:
        reasons: list[str] = []
        if "portal" in text and "playstation" in text:
            reasons.append("Matched PlayStation Portal")
            return "playstation_portal", "base", reasons
        if "vr2" in text or "ps vr2" in text or "psvr2" in text:
            reasons.append("Matched PS VR2")
            return "ps_vr2", "base", reasons
        if "pulse elite" in text or ("pulse" in text and "headset" in text):
            reasons.append("Matched PlayStation headset")
            return "pulse_headset", "base", reasons
        if "dualsense" in text or ("wireless controller" in text and "playstation" in text):
            reasons.append("Matched DualSense controller")
            return "dualsense", self._dualsense_variant(text), reasons
        if self._is_ps5(text):
            is_slim = "slim" in text
            is_digital = any(term in text for term in ["digital edition", "digital console", "senza disco", "all digital"])
            has_disc = any(term in text for term in ["disc", "disk", "standard", "lettore", "disco"])
            if is_slim and is_digital:
                reasons.append("Matched PS5 Slim Digital")
                return "ps5_slim_digital", "base", reasons
            if is_slim:
                reasons.append("Matched PS5 Slim Standard")
                return "ps5_slim_standard", "base", reasons
            if is_digital and not has_disc:
                reasons.append("Matched PS5 Digital")
                return "ps5_digital", "base", reasons
            reasons.append("Matched PS5 Standard")
            return "ps5_standard", "base", reasons
        return None, None, ["No supported product family matched"]

    def _condition_band(self, text: str, condition: str | None) -> str:
        source = self._clean(condition or "") + " " + text
        if any(term in source for term in ["new", "brand new", "sealed", "nuovo", "sigillato"]):
            return "new"
        if any(term in source for term in ["refurbished", "ricondizionato", "certified"]):
            return "refurbished"
        if any(term in source for term in ["used", "pre owned", "pre-owned", "usato", "ottime condizioni"]):
            return "used"
        return "unknown"

    def _accessories(self, text: str) -> list[str]:
        accessories = []
        if "controller" in text or "dualsense" in text:
            accessories.append("controller")
        if "charging station" in text or "base di ricarica" in text:
            accessories.append("charging_station")
        if "headset" in text or "cuffie" in text:
            accessories.append("headset")
        if "hdmi" in text:
            accessories.append("hdmi_cable")
        return accessories

    def _bundle_flags(self, text: str) -> list[str]:
        flags = []
        if "bundle" in text or "lotto" in text:
            flags.append("bundle")
        if re.search(r"\b\d+\s*(games|giochi)\b", text):
            flags.append("multiple_games")
        if "with games" in text or "con giochi" in text:
            flags.append("games_included")
        return flags

    def _controller_count(self, text: str) -> int | None:
        match = re.search(r"\b([2-4])\s*(controllers|controller|dualsense|pad)\b", text)
        return int(match.group(1)) if match else None

    def _is_ps5(self, text: str) -> bool:
        return bool(re.search(r"\bps5\b", text)) or "playstation 5" in text

    def _dualsense_variant(self, text: str) -> str:
        colors = {
            "white": ["white", "bianco"],
            "black": ["black", "nero", "midnight"],
            "red": ["red", "rosso"],
            "blue": ["blue", "blu"],
            "pink": ["pink", "rosa"],
        }
        for slug, terms in colors.items():
            if any(term in text for term in terms):
                return slug
        return "base"

    def _clean(self, value: str) -> str:
        return re.sub(r"\s+", " ", value.lower()).strip()

