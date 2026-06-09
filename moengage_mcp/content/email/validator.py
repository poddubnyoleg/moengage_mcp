"""Template validator enforcing TEMPLATE_GUIDELINES.md rules."""

import re
from dataclasses import dataclass, field
from typing import List

from moengage_mcp.content.email.schemas import (
    ButtonComponent,
    Component,
    DisclaimerComponent,
    DividerComponent,
    FooterComponent,
    HeaderComponent,
    ImageComponent,
    JinjaBlockComponent,
    SpacerComponent,
    TextComponent,
    TitleComponent,
)

PROHIBITED_CTA_PATTERNS = [
    r"\bfree\b",
    r"\bguaranteed\b",
    r"\bearn\s+free\b",
    r"\bdouble\s+your\b",
]


@dataclass
class ValidationIssue:
    severity: str  # "error" or "warning"
    rule: str
    message: str
    component_index: int | None = None


@dataclass
class ValidationResult:
    valid: bool
    errors: List[ValidationIssue] = field(default_factory=list)
    warnings: List[ValidationIssue] = field(default_factory=list)


class TemplateValidator:
    """Validates a list of Component objects against TEMPLATE_GUIDELINES.md rules."""

    def validate(self, components: list) -> ValidationResult:
        issues: List[ValidationIssue] = []

        self._check_required_components(components, issues)
        self._check_component_order(components, issues)
        self._check_single_jinja_block(components, issues)
        self._check_no_double_spacers(components, issues)
        self._check_divider_no_adjacent_spacer(components, issues)
        self._check_button_isolation(components, issues)
        self._check_disclaimer_isolation(components, issues)
        self._check_cta_text_compliance(components, issues)
        self._check_jinja_defaults(components, issues)

        self._check_header_spacer_height(components, issues)
        self._check_h1_spacer_height(components, issues)
        self._check_h2_spacer_height(components, issues)
        self._check_single_h1(components, issues)
        self._check_image_after_button(components, issues)
        self._check_footer_duplication(components, issues)

        errors = [i for i in issues if i.severity == "error"]
        warnings = [i for i in issues if i.severity == "warning"]

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )

    # --- Error rules (block publish) ---

    def _check_required_components(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        types = {c.type for c in components}
        for required in ("header", "disclaimer", "footer"):
            if required not in types:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        rule="required_components",
                        message=f"Missing required component: {required}",
                    )
                )

    def _check_component_order(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        if not components:
            return

        type_indices = {}
        for i, c in enumerate(components):
            if c.type not in type_indices:
                type_indices[c.type] = i

        # Jinja block must be first if present
        if "jinja_block" in type_indices and type_indices["jinja_block"] != 0:
            issues.append(
                ValidationIssue(
                    severity="error",
                    rule="component_order",
                    message="jinja_block must be the first component",
                    component_index=type_indices["jinja_block"],
                )
            )

        # Header must come before content components
        if "header" in type_indices:
            header_idx = type_indices["header"]
            content_types = {"title", "text", "button", "image"}
            for i, c in enumerate(components):
                if c.type in content_types and i < header_idx:
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="component_order",
                            message=f"Header must come before content components (found {c.type} at index {i} before header at index {header_idx})",
                            component_index=i,
                        )
                    )
                    break

        # Disclaimer must come before Footer
        if "disclaimer" in type_indices and "footer" in type_indices:
            if type_indices["disclaimer"] > type_indices["footer"]:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        rule="component_order",
                        message="Disclaimer must come before Footer",
                        component_index=type_indices["disclaimer"],
                    )
                )

        # Footer must be last non-spacer component
        if "footer" in type_indices:
            footer_idx = type_indices["footer"]
            for i in range(footer_idx + 1, len(components)):
                if components[i].type != "spacer":
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="component_order",
                            message=f"Footer must be the last component (found {components[i].type} after footer)",
                            component_index=i,
                        )
                    )
                    break

    def _check_single_jinja_block(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        jinja_indices = [i for i, c in enumerate(components) if c.type == "jinja_block"]
        if len(jinja_indices) > 1:
            for idx in jinja_indices[1:]:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        rule="single_jinja_block",
                        message="Only one jinja_block is allowed per template",
                        component_index=idx,
                    )
                )

    def _check_no_double_spacers(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i in range(1, len(components)):
            if components[i].type == "spacer" and components[i - 1].type == "spacer":
                issues.append(
                    ValidationIssue(
                        severity="error",
                        rule="no_double_spacers",
                        message="Two consecutive spacers found — use a single spacer with the higher value",
                        component_index=i,
                    )
                )

    def _check_divider_no_adjacent_spacer(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            if c.type == "divider":
                if i > 0 and components[i - 1].type == "spacer":
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="divider_no_adjacent_spacer",
                            message="No spacer should appear immediately before a divider (divider has built-in 10px padding)",
                            component_index=i - 1,
                        )
                    )
                if i < len(components) - 1 and components[i + 1].type == "spacer":
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="divider_no_adjacent_spacer",
                            message="No spacer should appear immediately after a divider (divider has built-in 10px padding)",
                            component_index=i + 1,
                        )
                    )

    def _check_button_isolation(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            if c.type == "button":
                if i == 0 or components[i - 1].type != "spacer":
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="button_isolation",
                            message="Button must have a spacer (16px) before it",
                            component_index=i,
                        )
                    )
                if i == len(components) - 1 or components[i + 1].type != "spacer":
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="button_isolation",
                            message="Button must have a spacer (16px) after it",
                            component_index=i,
                        )
                    )

    def _check_disclaimer_isolation(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            if c.type == "disclaimer":
                if i == 0 or components[i - 1].type != "spacer":
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="disclaimer_isolation",
                            message="Disclaimer must have a spacer (20px) before it",
                            component_index=i,
                        )
                    )
                if i == len(components) - 1 or components[i + 1].type != "spacer":
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            rule="disclaimer_isolation",
                            message="Disclaimer must have a spacer (20px) after it",
                            component_index=i,
                        )
                    )

    def _check_cta_text_compliance(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            if c.type == "button":
                text_lower = c.text.lower()
                for pattern in PROHIBITED_CTA_PATTERNS:
                    if re.search(pattern, text_lower):
                        issues.append(
                            ValidationIssue(
                                severity="error",
                                rule="cta_text_compliance",
                                message=f'Button text "{c.text}" violates non-financial advice rule (matched: {pattern})',
                                component_index=i,
                            )
                        )
                        break

    def _check_jinja_defaults(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            content = None
            if c.type == "jinja_block":
                content = c.jinja_code
            elif c.type == "text":
                # Check text components for inline Jinja with UserAttribute
                content = c.text

            if content:
                # Find UserAttribute[ accesses without |default(
                matches = re.findall(r"UserAttribute\[[^\]]+\]", content)
                for match in matches:
                    # Check the surrounding context for |default(
                    # Look for the match in the full code and check if followed by |default(
                    pattern = re.escape(match) + r"(?!\s*\|\s*default\()"
                    # Check in the broader context
                    lines = content.split("\n")
                    for line in lines:
                        if match in line and "|default(" not in line:
                            component_name = (
                                "jinja_block"
                                if c.type == "jinja_block"
                                else "text component"
                            )
                            issues.append(
                                ValidationIssue(
                                    severity="error",
                                    rule="jinja_defaults",
                                    message=f'UserAttribute access "{match}" in {component_name} must use |default() filter',
                                    component_index=i,
                                )
                            )
                            break

    # --- Warning rules (advisory) ---

    def _check_header_spacer_height(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            if c.type == "header" and i + 1 < len(components):
                nxt = components[i + 1]
                if nxt.type == "spacer" and nxt.height != 32:
                    issues.append(
                        ValidationIssue(
                            severity="warning",
                            rule="header_spacer_height",
                            message=f"Spacer after header should be 32px (found {nxt.height}px)",
                            component_index=i + 1,
                        )
                    )

    def _check_h1_spacer_height(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            if c.type == "title" and c.level == 1 and i + 1 < len(components):
                nxt = components[i + 1]
                if nxt.type == "spacer" and nxt.height != 20:
                    issues.append(
                        ValidationIssue(
                            severity="warning",
                            rule="h1_spacer_height",
                            message=f"Spacer after h1 title should be 20px (found {nxt.height}px)",
                            component_index=i + 1,
                        )
                    )

    def _check_h2_spacer_height(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        for i, c in enumerate(components):
            if c.type == "title" and c.level == 2 and i + 1 < len(components):
                nxt = components[i + 1]
                if nxt.type == "spacer" and nxt.height != 12:
                    issues.append(
                        ValidationIssue(
                            severity="warning",
                            rule="h2_spacer_height",
                            message=f"Spacer after h2 title should be 12px (found {nxt.height}px)",
                            component_index=i + 1,
                        )
                    )

    def _check_single_h1(self, components: list, issues: List[ValidationIssue]) -> None:
        h1_indices = [
            i for i, c in enumerate(components) if c.type == "title" and c.level == 1
        ]
        if len(h1_indices) > 1:
            for idx in h1_indices[1:]:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        rule="single_h1",
                        message="Only one h1 title is recommended per email",
                        component_index=idx,
                    )
                )

    def _check_image_after_button(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        first_button = None
        for i, c in enumerate(components):
            if c.type == "button" and first_button is None:
                first_button = i
            if c.type == "image" and first_button is None:
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        rule="image_after_button",
                        message="Images should appear after the first button, not before",
                        component_index=i,
                    )
                )

    def _check_footer_duplication(
        self, components: list, issues: List[ValidationIssue]
    ) -> None:
        footer_keywords = [
            "privacy",
            "terms of use",
            "terms",
            "help",
            "support",
            "unsubscribe",
            "twitter",
            "linkedin",
            "telegram",
            "discord",
        ]
        for i, c in enumerate(components):
            if c.type in ("text", "button"):
                text_lower = c.text.lower()
                for keyword in footer_keywords:
                    if keyword in text_lower:
                        issues.append(
                            ValidationIssue(
                                severity="warning",
                                rule="footer_duplication",
                                message=f'Content at index {i} contains "{keyword}" which is already in the footer',
                                component_index=i,
                            )
                        )
                        break
