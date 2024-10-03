import os
from json import loads
from pathlib import Path
from typing import Dict

import requests
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env
load_dotenv()


def get_jwt_token() -> str:
    """Get the jwt token from the stuprofile API.

    :raises Exception: Authentication error
    :return: A python object containing the access token.
    """
    user = os.getenv("APIUSER")
    password = os.getenv("PASSWORD")

    payload = {"username": user, "password": password}
    response = requests.post(os.getenv("AUTH_URL"), json=payload)

    if response.status_code == 200:
        return response.json().get("access")

    raise Exception("Failed to authenticate", response.status_code, response.text)


def get_combined_viewset_from_json() -> Dict:  # noqa: FA100
    """Get data from a saved json.

    :return: Collected data from teachers
    """
    content = Path("src/Data/all_data.json").read_text(encoding="utf-8")
    return loads(content)  # noqa: DOC201


def get_combined_viewset(jwt_token: str) -> Dict:  # noqa: FA100
    """Recupera um viewset contendo várias informações da base de dados.

    :param jwt_token: Token para autenticação JWT
    :raises Exception: Excessão personalizada para caso a requisição retorne com erro.
    :return: Um dicionário contendo os dados solicitados
    """
    api_url = "https://web-production-9a4d.up.railway.app/api/api"
    headers = {"Authorization": f"Bearer {jwt_token}"}
    response = requests.get(api_url, headers=headers)

    if response.status_code == 200:
        return response.json()

    msg = "Failed to fetch data"
    raise Exception(msg, response.status_code, response.text)


def get_competences(jwt_token: str) -> Dict:  # noqa: FA100
    """_summary_.

    :param jwt_token: _description_
    :raises Exception: _description_
    :return: _description_
    """
    api_url = "https://web-production-9a4d.up.railway.app/api/listar-competencias/"
    headers = {"Authorization": f"Bearer {jwt_token}"}
    response = requests.get(api_url, headers=headers)

    if response.status_code == 200:
        return response.json()

    msg = "Failed to fetch data"
    raise Exception(msg, response.status_code, response.text)


def get_competences_from_json() -> Dict:  # noqa: FA100
    """_summary_.

    :return: _description_
    """
    data = {}
    content = Path("src/Data/all_data.json").read_text(encoding="utf-8")
    data = loads(content)

    return data["competencias"]  # noqa: DOC201
