"""
MoEngage Template API - Unified interface for email template operations.

Provides simplified methods for:
- Creating email templates (POST /custom-templates/email)
- Updating email templates (PUT /custom-templates/email)
- Searching email templates (POST /custom-templates/email/search)
"""

from typing import Dict, Any, Optional, List
from moengage_mcp.shared.moengage_client import MoEngageClient


class TemplateAPI(MoEngageClient):
    """
    Unified API client for MoEngage email template operations.

    Extends MoEngageClient with high-level methods for template
    creation, updates, and search. No local storage - MoEngage is
    the sole source of truth.
    """

    def create(
        self,
        email_content: str,
        template_id: str,
        template_name: str,
        template_version: str,
        subject: str,
        sender_name: str,
        created_by: str,
        preview_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a new email template in MoEngage.

        Args:
            email_content: Complete HTML email template content
            template_id: Unique template identifier
            template_name: Human-readable template name
            template_version: Template version string (e.g., "v1.0")
            subject: Email subject line
            sender_name: Sender name displayed in recipient inbox
            created_by: Creator identifier (e.g., email address)
            preview_text: Preview text shown in inbox (optional)

        Returns:
            Dictionary containing:
                - success (bool): Whether creation succeeded
                - external_template_id (str): MoEngage template ID (if successful)
                - error (str): Error message (if failed)
        """
        payload = {
            "basic_details": {
                "subject": subject,
                "email_content": email_content,
                "sender_name": sender_name,
                "preview_text": preview_text or "",
                "attachments": [],
            },
            "meta_info": {
                "template_id": template_id,
                "template_name": template_name,
                "template_version": template_version,
                "created_by": created_by,
            },
        }

        result = self._request("POST", "/custom-templates/email", payload)

        if result["success"]:
            external_template_id = result["response"].get("external_template_id")
            return {
                "success": True,
                "external_template_id": external_template_id,
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "Unknown error"),
                "status_code": result.get("status_code"),
                "api_response": result.get("api_response", ""),
            }

    def update(
        self,
        external_template_id: str,
        email_content: str,
        template_name: str,
        template_version: str,
        subject: str,
        sender_name: str,
        updated_by: str,
        preview_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Update an existing email template in MoEngage.

        Args:
            external_template_id: MoEngage template ID (from create or search)
            email_content: Updated HTML email template content
            template_name: Template name
            template_version: New version string
            subject: Email subject line
            sender_name: Sender name displayed in recipient inbox
            updated_by: Updater identifier (e.g., email address)
            preview_text: Preview text shown in inbox (optional)

        Returns:
            Dictionary containing:
                - success (bool): Whether update succeeded
                - external_template_id (str): MoEngage template ID
                - error (str): Error message (if failed)
        """
        payload = {
            "external_template_id": external_template_id,
            "update_campaigns": False,  # Never update active campaigns automatically
            "basic_details": {
                "subject": subject,
                "email_content": email_content,
                "sender_name": sender_name,
                "preview_text": preview_text or "",
                "attachments": [],
            },
            "meta_info": {
                "template_name": template_name,
                "template_version": template_version,
                "updated_by": updated_by,
            },
        }

        result = self._request("PUT", "/custom-templates/email", payload)

        if result["success"]:
            return {
                "success": True,
                "external_template_id": external_template_id,
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "Unknown error"),
                "status_code": result.get("status_code"),
                "api_response": result.get("api_response", ""),
            }

    def search(
        self,
        page: int = 1,
        entries: int = 10,
        template_name: Optional[str] = None,
        template_id: Optional[str] = None,
        external_template_id: Optional[str] = None,
        external_template_version: Optional[int] = None,
        template_source: Optional[List[str]] = None,
        template_type: Optional[List[str]] = None,
        version: Optional[str] = None,
        created_by: Optional[List[str]] = None,
        updated_by: Optional[List[str]] = None,
        sort_by: Optional[str] = None,
        sort_order: Optional[str] = None,
        include_html: bool = False,
    ) -> Dict[str, Any]:
        """
        Search for email templates in MoEngage.

        Args:
            page: Page number (default: 1)
            entries: Entries per page, max 15 (default: 10)
            template_name: Filter by template name (partial match)
            template_id: Filter by template_id (exact match)
            external_template_id: Fetch specific template by external_template_id
            template_source: Filter by source, e.g. ["API", "MOENGAGE"]
            template_type: Filter by type, e.g. ["CUSTOM", "PRE_BUILT"]
            version: Filter by specific template version
            created_by: Filter by creator emails, e.g. ["user@example.com"]
            updated_by: Filter by updater emails, e.g. ["user@example.com"]
            sort_by: Sort field ("template_name", "last_modified_date", "last_modified_by")
            sort_order: Sort order ("ASCENDING", "DESCENDING")
            include_html: Include email_content HTML (default: False to prevent overflow)

        Returns:
            Dictionary containing:
                - success (bool): Whether search succeeded
                - templates (list): List of template objects (HTML stripped if include_html=False)
                - total (int): Total count of matching templates
                - page (int): Current page number
                - entries (int): Entries per page
                - has_more (bool): Whether more pages exist
                - error (str): Error message (if failed)
        """
        # Enforce API limit
        if entries > 15:
            entries = 15

        payload: Dict[str, Any] = {
            "page": page,
            "entries": entries,
            "is_count_required": True,  # Always get total count for pagination
        }

        # Add filters if provided
        if template_name:
            payload["template_name"] = template_name

        if template_id:
            payload["template_id"] = template_id

        if external_template_id:
            # Use external_template_ids array format for exact lookup.
            # external_template_version pins a specific revision; defaults to 1
            # (caller should pass the version seen in search_templates for latest HTML).
            payload["external_template_ids"] = [
                {
                    "external_template_id": external_template_id,
                    "version": external_template_version if external_template_version is not None else 1,
                }
            ]

        if template_source:
            payload["template_source"] = template_source

        if template_type:
            payload["template_type"] = template_type

        if version:
            payload["template_version"] = version

        if created_by:
            payload["created_by"] = created_by

        if updated_by:
            payload["updated_by"] = updated_by

        # Add sorting if specified
        if sort_by and sort_order:
            payload["sort_params"] = [{sort_by: sort_order}]

        result = self._request("POST", "/custom-templates/email/search", payload)

        if result["success"]:
            response_data = result["response"]
            templates = response_data.get("data", [])
            total = response_data.get("total_templates", 0)

            # Strip large HTML fields if include_html is False
            if not include_html:
                for template in templates:
                    if "basic_details" in template:
                        # Remove email_content (huge raw HTML)
                        template["basic_details"].pop("email_content", None)
                        # Remove email_content_json (huge JSON structure)
                        template["basic_details"].pop("email_content_json", None)

            # Calculate if more pages exist
            has_more = total > (page * entries)

            return {
                "success": True,
                "templates": templates,
                "total": total,
                "page": page,
                "entries": entries,
                "has_more": has_more,
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "Unknown error"),
                "templates": [],
            }
