"""
MoEngage API Client - Base class for MoEngage API interactions.

Provides shared authentication, headers, and request handling for all MoEngage API operations.
"""

import os
import base64
import requests
from typing import Dict, Any, Optional, Literal
from dotenv import load_dotenv

load_dotenv()


class MoEngageClient:
    """
    Base class for MoEngage API clients.

    Handles authentication, headers construction, and HTTP request execution
    with unified error handling.

    Attributes:
        api_key: MoEngage Custom Templates API key
        workspace_id: MoEngage workspace identifier
        data_center: Data center code (e.g., "02", "03")
        base_url: Constructed API base URL
        headers: HTTP headers for API requests (includes Basic Auth)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        workspace_id: Optional[str] = None,
        data_center: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        """
        Initialize the MoEngage client.

        Args:
            api_key: MoEngage API key (loads from MOENGAGE_API_KEY env var if not provided)
            workspace_id: Workspace ID (loads from MOENGAGE_WORKSPACE_ID env var if not provided)
            data_center: Data center code (loads from MOENGAGE_DATA_CENTER env var, defaults to "02")
            base_url: Override the constructed API base URL (optional; defaults to
                https://api-{data_center}.moengage.com/v1.0)

        Raises:
            ValueError: If API key or workspace ID are missing
        """
        self.api_key = api_key or os.getenv("MOENGAGE_API_KEY")
        self.workspace_id = workspace_id or os.getenv("MOENGAGE_WORKSPACE_ID")
        self.data_center = data_center or os.getenv("MOENGAGE_DATA_CENTER", "02")

        if not self.api_key or not self.workspace_id:
            raise ValueError(
                "API key and workspace ID are required. "
                "Set MOENGAGE_API_KEY and MOENGAGE_WORKSPACE_ID environment variables."
            )

        # Construct base URL — allow caller to override for subclasses or testing
        self.base_url = base_url if base_url is not None else f"https://api-{self.data_center}.moengage.com/v1.0"

        # Set up Basic Auth headers
        auth_string = f"{self.workspace_id}:{self.api_key}"
        auth_bytes = auth_string.encode("ascii")
        base64_bytes = base64.b64encode(auth_bytes)
        base64_auth = base64_bytes.decode("ascii")

        self.headers = {
            "Authorization": f"Basic {base64_auth}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: Literal["GET", "POST", "PUT", "PATCH"],
        endpoint: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request to MoEngage API.

        Args:
            method: HTTP method (GET, POST, PUT, PATCH)
            endpoint: API endpoint path (e.g., "/custom-templates/email")
            payload: Request body as dictionary (optional)

        Returns:
            Dictionary containing:
                - success (bool): Whether request succeeded
                - response (dict): API response body (if successful)
                - error (str): Error message (if failed)
                - status_code (int): HTTP status code
        """
        url = f"{self.base_url}{endpoint}"

        try:
            if method == "GET":
                response = requests.get(url, headers=self.headers, timeout=30)
            elif method == "POST":
                response = requests.post(
                    url, headers=self.headers, json=payload, timeout=30
                )
            elif method == "PUT":
                response = requests.put(
                    url, headers=self.headers, json=payload, timeout=30
                )
            elif method == "PATCH":
                response = requests.patch(
                    url, headers=self.headers, json=payload, timeout=30
                )
            else:
                return {"success": False, "error": f"Unsupported method: {method}"}

            # Check for successful response (202 = accepted, e.g. segment archive)
            if response.status_code in (200, 201, 202, 204):
                body = response.json() if response.content else {}
                return {
                    "success": True,
                    "response": body,
                    "status_code": response.status_code,
                }
            else:
                # Rate limit detection
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After", "")
                    # Parse body — 429 uses the same error schema
                    try:
                        error_data = response.json()
                        error_obj = error_data.get("error", {})
                        error_msg = error_obj.get(
                            "message", "Rate limit exceeded"
                        )
                        error_details = error_obj.get("details", [])
                        request_id = error_obj.get("request_id", "")
                    except Exception:
                        error_msg = "Rate limit exceeded"
                        error_details = []
                        request_id = ""
                    resp = {
                        "success": False,
                        "error": error_msg,
                        "status_code": 429,
                        "rate_limited": True,
                        "retry_after": retry_after,
                        "api_response": response.text,
                    }
                    if error_details:
                        resp["error_details"] = error_details
                    if request_id:
                        resp["request_id"] = request_id
                    return resp

                # Parse error from response if available
                try:
                    error_data = response.json()
                    error_obj = error_data.get("error", {})
                    error_msg = error_obj.get(
                        "message", f"HTTP {response.status_code}"
                    )
                    error_details = error_obj.get("details", [])
                    request_id = error_obj.get("request_id", "")
                except Exception:
                    error_msg = f"HTTP {response.status_code}: {response.text[:200]}"
                    error_details = []
                    request_id = ""

                return {
                    "success": False,
                    "error": error_msg,
                    "status_code": response.status_code,
                    "api_response": response.text,
                    "error_details": error_details,
                    "request_id": request_id,
                }

        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "Request timeout (30s)",
                "status_code": 0,
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": f"Request failed: {str(e)}",
                "status_code": 0,
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}",
                "status_code": 0,
            }
