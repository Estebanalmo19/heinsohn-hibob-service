import os
import requests
from dotenv import load_dotenv

load_dotenv()


class HeinsohnClient:
    def __init__(self):
        self.base_url = os.getenv("HEINSOHN_BASE_URL")
        self.username = os.getenv("HEINSOHN_USERNAME")
        self.password = os.getenv("HEINSOHN_PASSWORD")
        self.token = None

        if not self.base_url or not self.username or not self.password:
            raise ValueError("Missing HEINSOHN_BASE_URL, HEINSOHN_USERNAME or HEINSOHN_PASSWORD in .env")

        self.base_url = self.base_url.rstrip("/")

    def authenticate(self):
        url = f"{self.base_url}/services/authentication/autenticarExterno"

        payload = {
            "usuario": self.username,
            "contrasena": self.password
        }

        response = requests.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=60
        )

        data = self._handle_response(response)

        self.token = (
            data.get("token")
            or data.get("tokenNomina")
            or data.get("access_token")
        )

        if not self.token:
            raise ValueError(f"No token found in Heinsohn response: {data}")

        return data

    def _headers(self):
        if not self.token:
            self.authenticate()

        return {
            "Content-Type": "application/json",
            "token": self.token
        }

    def post(self, endpoint: str, payload: dict):
        url = f"{self.base_url}{endpoint}"

        response = requests.post(
            url,
            json=payload,
            headers=self._headers(),
            timeout=60
        )

        return self._handle_response(response)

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