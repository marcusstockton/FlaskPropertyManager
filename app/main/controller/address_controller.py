"""Address Controller API Endpoints"""

import json
import os

import requests
from flask import Response, current_app

from flask import make_response
from flask_restx import Namespace, Resource

from ..util.decorator import token_required
from ..util.dto.address_dto import AddressDto
from ...main import redis_client

api: Namespace = AddressDto.api


@api.route("/get-auto-suggestion/<search>", methods=["GET"])
class AddressSearchList(Resource):
    """Looks up address's from postcode"""

    @token_required
    @api.doc("search for address by postcode")
    def get(
        self, search
    ) -> (
        Response
    ):  # TODO - Move this into a service. Also, is this the best implementation?
        """Calls off to hereapi to get location details"""
        cache_key = f"address-autosuggest:{search}"
        cached_response = redis_client.get(cache_key)
        if cached_response is not None:
            cached_data = json.loads(cached_response)
            return make_response(
                cached_data["data"], cached_data["status_code"]
            )

        _apiKey: str | None = os.getenv("HERE_Maps_API_Key")
        _ukLatLong = "55.3781,3.4360"
        _countryCode = "GBP"

        url = (
            f"https://autosuggest.search.hereapi.com/v1/autosuggest?at={_ukLatLong}&countryCode={_countryCode}"
            f"&limit=50&lang=en&q={search}&apiKey={_apiKey}"
        )
        current_app.logger.debug(f"{AddressSearchList.__name__} calling {url}")
        try:
            r: requests.Response = requests.get(url=url, timeout=15)
            data = r.json()
            redis_client.setex(
                cache_key,
                50,
                json.dumps({"data": data, "status_code": r.status_code}),
            )
            return make_response(data, r.status_code)
        except requests.HTTPError as err:
            current_app.logger.error(f"{AddressSearchList.__name__} call failed {err}")
            return make_response(err, err.response.status_code)
