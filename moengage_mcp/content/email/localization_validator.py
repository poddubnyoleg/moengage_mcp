"""Localization Validator — check translation completeness and integrity."""

from __future__ import annotations

import re
from typing import List

from moengage_mcp.content.email.html_analyzer import ContentNode


_JINJA_PATTERN = re.compile(r'(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})', re.DOTALL)
_HTML_TAG_PATTERN = re.compile(r'<[^>]+>')


def _extract_jinja_expressions(text: str) -> List[str]:
    return _JINJA_PATTERN.findall(text)


def _extract_html_tags(text: str) -> List[str]:
    return _HTML_TAG_PATTERN.findall(text)


class LocalizationValidator:
    """Validate localization completeness and integrity."""

    def validate_completeness(
        self,
        content_nodes: List[ContentNode],
        translations: list,
    ) -> dict:
        """Check that all localizable nodes have translations.

        Args:
            content_nodes: ContentNode list from HtmlAnalyzer.
            translations: List with .id and .translated_text attributes.

        Returns:
            Dict with total_localizable, translated_count, missing_count, missing_ids.
        """
        localizable_ids = {n.id for n in content_nodes if n.localizable}
        translation_ids = {t.id for t in translations}

        translated = localizable_ids & translation_ids
        missing = localizable_ids - translation_ids

        return {
            "total_localizable": len(localizable_ids),
            "translated_count": len(translated),
            "missing_count": len(missing),
            "missing_ids": sorted(missing),
        }

    def validate_jinja_integrity(
        self,
        content_nodes: List[ContentNode],
        translations: list,
    ) -> dict:
        """Check that Jinja expressions are preserved in translations.

        Args:
            content_nodes: ContentNode list from HtmlAnalyzer.
            translations: List with .id and .translated_text attributes.

        Returns:
            Dict with ok flag, violations list.
        """
        translation_map = {t.id: t.translated_text for t in translations}
        node_map = {n.id: n for n in content_nodes}

        violations = []
        for node_id, translated_text in translation_map.items():
            node = node_map.get(node_id)
            if not node or not node.jinja_expressions:
                continue

            for expr in node.jinja_expressions:
                if expr not in translated_text:
                    violations.append({
                        "node_id": node_id,
                        "context": node.context,
                        "missing_expression": expr,
                        "hint": "Jinja expressions must be preserved exactly in translations",
                    })

        return {
            "ok": len(violations) == 0,
            "violations": violations,
        }

    def validate_html_tags(
        self,
        content_nodes: List[ContentNode],
        translations: list,
    ) -> dict:
        """Check that HTML formatting tags are balanced in translations.

        Args:
            content_nodes: ContentNode list from HtmlAnalyzer.
            translations: List with .id and .translated_text attributes.

        Returns:
            Dict with ok flag, issues list.
        """
        translation_map = {t.id: t.translated_text for t in translations}
        node_map = {n.id: n for n in content_nodes}

        issues = []
        for node_id, translated_text in translation_map.items():
            node = node_map.get(node_id)
            if not node:
                continue

            original_tags = _extract_html_tags(node.text)
            translated_tags = _extract_html_tags(translated_text)

            # Check opening/closing tag balance
            original_opens = [t for t in original_tags if not t.startswith('</') and not t.endswith('/>')]
            original_closes = [t for t in original_tags if t.startswith('</')]
            translated_opens = [t for t in translated_tags if not t.startswith('</') and not t.endswith('/>')]
            translated_closes = [t for t in translated_tags if t.startswith('</')]

            if len(original_opens) != len(translated_opens):
                issues.append({
                    "node_id": node_id,
                    "context": node.context,
                    "issue": f"Opening tag count mismatch: original {len(original_opens)}, translated {len(translated_opens)}",
                })
            if len(original_closes) != len(translated_closes):
                issues.append({
                    "node_id": node_id,
                    "context": node.context,
                    "issue": f"Closing tag count mismatch: original {len(original_closes)}, translated {len(translated_closes)}",
                })

        return {
            "ok": len(issues) == 0,
            "issues": issues,
        }

    def validate_all(
        self,
        content_nodes: List[ContentNode],
        translations: list,
    ) -> dict:
        """Run all validation checks.

        Returns:
            Combined validation report.
        """
        completeness = self.validate_completeness(content_nodes, translations)
        jinja = self.validate_jinja_integrity(content_nodes, translations)
        html_tags = self.validate_html_tags(content_nodes, translations)

        return {
            "ok": jinja["ok"] and html_tags["ok"],
            "completeness": completeness,
            "jinja_integrity": jinja,
            "html_tags": html_tags,
        }
