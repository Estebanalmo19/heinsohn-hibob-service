import os
import requests
from dotenv import load_dotenv

load_dotenv()


class HiBobClient:
    def __init__(self):
        self.base_url = os.getenv("HIBOB_BASE_URL", "https://api.hibob.com/v1")
        self.service_user = os.getenv("HIBOB_SERVICE_USER")
        self.token = os.getenv("HIBOB_TOKEN")

        if not self.service_user or not self.token:
            raise ValueError("Missing HIBOB_SERVICE_USER or HIBOB_TOKEN in .env")

    def get(self, endpoint: str):
        url = f"{self.base_url}{endpoint}"
        response = requests.get(
            url,
            auth=(self.service_user, self.token),
            headers={"Accept": "application/json"},
            timeout=30,
        )
        return self._handle_response(response)

    def post(self, endpoint: str, payload: dict):
        url = f"{self.base_url}{endpoint}"
        response = requests.post(
            url,
            auth=(self.service_user, self.token),
            json=payload,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=60,
        )
        return self._handle_response(response)

    def get_fields(self):
        return self.get("/company/people/fields")

    def search_people(self, fields: list[str], show_inactive: bool = False):
        payload = {
            "fields": fields,
            "showInactive": show_inactive
        }
        return self.post("/people/search", payload)

    def _handle_response(self, response):
        try:
            data = response.json()
        except Exception:
            data = response.text

        if response.status_code < 200 or response.status_code >= 300:
            raise Exception({
                "status_code": response.status_code,
                "response": data
            })

        return data