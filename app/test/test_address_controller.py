import json
from unittest import TestCase
from unittest.mock import patch

from app.main import create_app
from app.main.controller.address_controller import AddressSearchList


class TestAddressSearchCache(TestCase):
    def setUp(self) -> None:
        self.app = create_app("test")

    @patch("app.main.controller.address_controller.requests.get")
    @patch("app.main.controller.address_controller.redis_client.setex")
    @patch(
        "app.main.controller.address_controller.redis_client.get",
        return_value=None,
    )
    def test_cache_miss_fetches_and_stores_address_results(
        self, redis_get, redis_setex, here_get
    ) -> None:
        payload = {"items": [{"title": "Test address"}]}
        here_get.return_value.json.return_value = payload
        here_get.return_value.status_code = 200

        with self.app.test_request_context(
            "/address/get-auto-suggestion/test"
        ):
            with patch(
                "app.main.util.decorator.Auth.get_logged_in_user",
                return_value=({"data": {"user_id": 1}}, 200),
            ):
                response = AddressSearchList().get("test")

        self.assertEqual(200, response.status_code)
        self.assertEqual(payload, response.get_json())
        redis_get.assert_called_once_with("address-autosuggest:test")
        redis_setex.assert_called_once_with(
            "address-autosuggest:test",
            50,
            json.dumps({"data": payload, "status_code": 200}),
        )
        here_get.assert_called_once()

    @patch("app.main.controller.address_controller.requests.get")
    @patch("app.main.controller.address_controller.redis_client.setex")
    @patch(
        "app.main.controller.address_controller.redis_client.get",
        return_value=json.dumps(
            {"data": {"items": []}, "status_code": 200}
        ),
    )
    def test_cache_hit_skips_address_provider(
        self, redis_get, redis_setex, here_get
    ) -> None:
        with self.app.test_request_context(
            "/address/get-auto-suggestion/test"
        ):
            with patch(
                "app.main.util.decorator.Auth.get_logged_in_user",
                return_value=({"data": {"user_id": 1}}, 200),
            ):
                response = AddressSearchList().get("test")

        self.assertEqual(200, response.status_code)
        self.assertEqual({"items": []}, response.get_json())
        redis_get.assert_called_once_with("address-autosuggest:test")
        redis_setex.assert_not_called()
        here_get.assert_not_called()
