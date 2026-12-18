#!/usr/bin/env python
# -*- coding: utf-8 -*-

from urllib.parse import urlencode

import requests
from cleep.core import CleepRenderer
from cleep.exception import CommandError
from cleep.profiles.alertprofile import AlertProfile

__all__ = ["Freemobilesms"]


class Freemobilesms(CleepRenderer):
    """
    FreemobileSms application.

    Renders ``AlertProfile`` alerts as SMS via the Free Mobile notification API.
    """

    MODULE_AUTHOR = "Cleep"
    MODULE_VERSION = "2.0.0"
    MODULE_PRICE = 0.0
    MODULE_CATEGORY = "SERVICE"
    MODULE_DEPS = []
    MODULE_DESCRIPTION = "Sends you SMS alerts using french Freemobile provider."
    MODULE_LONGDESCRIPTION = (
        "French Freemobile telecom provider gives a way to send to you (and only you) "
        "freely SMS using your account. Configure this application and your device will "
        "be able to send you some message directly on your mobile."
    )
    MODULE_TAGS = ["sms", "alert", "freemobile"]
    MODULE_COUNTRY = "fr"
    MODULE_URLSITE = "https://github.com/CleepDevice/cleepapp-freemobilesms"
    MODULE_URLHELP = None
    MODULE_URLBUGS = "https://github.com/CleepDevice/cleepapp-freemobilesms/issues"
    MODULE_URLINFO = "https://mobile.free.fr/"

    MODULE_CONFIG_FILE = "freemobilesms.conf"
    DEFAULT_CONFIG = {"userid": None, "apikey": None}

    RENDERER_PROFILES = [AlertProfile]

    FREEMOBILESMS_API_URL = "https://smsapi.free-mobile.fr/sendmsg"
    FREEMOBILESMS_TIMEOUT_S = 5.0
    FREEMOBILESMS_RESPONSE = {
        200: "Message sent",
        400: "Missing parameter",
        402: "SMS limit reached",
        403: "Service not enabled",
        500: "Server error",
    }

    def __init__(self, bootstrap, debug_enabled):
        """
        Constructor

        Args:
            bootstrap (dict): bootstrap objects
            debug_enabled (bool): debug status
        """
        CleepRenderer.__init__(self, bootstrap, debug_enabled)

    def get_module_config(self):
        """
        Return module configuration for the UI (API key is never exposed).

        Returns:
            dict: configuration::

                {
                    userid (str|None): Free Mobile user id,
                    configured (bool): True when userid and API key are stored,
                }
        """
        config = self._get_config()
        userid = config.get("userid")
        apikey = config.get("apikey")
        return {
            "userid": userid,
            "configured": bool(userid) and bool(apikey),
        }

    def set_credentials(self, userid, apikey=None):
        """
        Set FreemobileSms credentials

        Args:
            userid (str): userid (8 digits)
            apikey (str, optional): API key. Empty/None keeps the previously stored key.

        Returns:
            bool: True if credentials saved successfully
        """
        if isinstance(userid, str):
            userid = userid.strip()
        if isinstance(apikey, str):
            apikey = apikey.strip() or None

        self._check_parameters(
            [
                {
                    "name": "userid",
                    "value": userid,
                    "type": str,
                    "none": False,
                    "empty": False,
                    "validator": lambda val: len(val) == 8 and val.isdigit(),
                    "message": "Userid must be 8 digits",
                },
                {
                    "name": "apikey",
                    "value": apikey,
                    "type": str,
                    "none": True,
                    "empty": True,
                },
            ]
        )

        data = {"userid": userid}
        if apikey:
            data["apikey"] = apikey
        elif not self._get_config().get("apikey"):
            raise CommandError("Please fill the API key")

        return self._update_config(data)

    def send_sms(self, message):
        """
        Send sms message

        Args:
            message (str): message to send

        Returns:
            bool: True if the SMS was accepted by Free Mobile

        Raises:
            CommandError: credentials missing or Free Mobile API error
        """
        try:
            status = self.__deliver_sms(message)
        except CommandError:
            raise
        except Exception as error:
            self.logger.exception("Error sending sms:")
            raise CommandError("Internal error (see logs)") from error

        if status != 200:
            error_message = self.FREEMOBILESMS_RESPONSE.get(status, "Unknown error [%s]" % status)
            self.logger.error("Error sending SMS: %s [%s]", error_message, status)
            raise CommandError(error_message)
        return True

    def test(self):
        """
        Send test sms

        Returns:
            bool: True if test succeed

        Raises:
            CommandError: failed to send SMS
        """
        return self.send_sms("Hello this is Cleep")

    def on_render(self, profile_name, profile_values):
        """
        Render an alert profile as SMS

        Args:
            profile_name (str): profile name
            profile_values (dict): profile values to render

        Returns:
            bool: True if render succeed, False otherwise
        """
        message = (profile_values or {}).get("message") or "No message"
        try:
            status = self.__deliver_sms(message)
        except CommandError:
            self.logger.warning("Unable to send SMS because credentials are not configured")
            return False
        except Exception:
            self.logger.exception("Unable to send sms:")
            return False

        if status != 200:
            self.logger.error(
                "Unable to send SMS: %s [%s]",
                self.FREEMOBILESMS_RESPONSE.get(status, "Unknown error [%s]" % status),
                status,
            )
            return False

        self.logger.info("SMS sent successfully")
        return True

    def __get_credentials(self):
        """
        Get credentials from config

        Returns:
            tuple: ``(user_id, api_key)``

        Raises:
            CommandError: when credentials are missing
        """
        config = self._get_config()
        userid = config.get("userid")
        apikey = config.get("apikey")
        if not userid or not apikey:
            raise CommandError("Please fill credentials first")

        return userid, apikey

    def __deliver_sms(self, message):
        """
        Build the Free Mobile request and return the HTTP status code.

        Args:
            message (str): SMS body

        Returns:
            int: HTTP status code

        Raises:
            CommandError: missing credentials
            Exception: network / request failures
        """
        user_id, api_key = self.__get_credentials()
        params = urlencode({"user": user_id, "pass": api_key, "msg": message or ""})
        # Never log the query string — it contains the API key.
        self.logger.debug("Sending SMS (%s chars)", len(message or ""))
        return self.__send_request(params)

    def __send_request(self, params):
        """
        Send request to Free Mobile SMS API

        Args:
            params (str): url-encoded query string

        Returns:
            int: response status code
        """
        url = "%s?%s" % (self.FREEMOBILESMS_API_URL, params)
        response = requests.get(url, timeout=self.FREEMOBILESMS_TIMEOUT_S)
        status = response.status_code
        self.logger.debug("Free Mobile SMS API status: %s", status)
        return status
