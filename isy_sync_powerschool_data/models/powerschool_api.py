# -*- coding: utf-8 -*-

import base64
import logging

import requests

_logger = logging.getLogger(__name__)

POWERSCHOOL_TOKEN_URL = 'https://powerschool.isyedu.org/oauth/access_token/'
POWERSCHOOL_CLIENT_ID = '07d8b31f-5904-4932-80cb-08b4e495920d'
POWERSCHOOL_CLIENT_SECRET = 'e6f48f28-b04f-490f-9412-5b20f19f0684'


def get_powerschool_headers():
    mydata = POWERSCHOOL_CLIENT_ID + ':' + POWERSCHOOL_CLIENT_SECRET
    mysecret = base64.b64encode(mydata.encode('utf-8'))
    response = requests.post(
        POWERSCHOOL_TOKEN_URL,
        headers={'Authorization': 'Basic ' + mysecret.decode('utf-8')},
        data={'grant_type': 'client_credentials'},
    )
    response.raise_for_status()
    access_token = response.json()['access_token']
    return {
        'Authorization': 'Bearer ' + access_token,
        'Content-Type': 'application/json',
    }
