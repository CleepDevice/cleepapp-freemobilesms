#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging
import unittest
from unittest.mock import Mock

import responses
from cleep.exception import CommandError, InvalidParameter, MissingParameter
from cleep.libs.tests import session
from cleep.libs.tests.common import get_log_level

from backend.freemobilesms import Freemobilesms

LOG_LEVEL = get_log_level()


class TestsFreemobilesms(unittest.TestCase):
    def setUp(self):
        self.session = session.TestSession(self)
        logging.basicConfig(
            level=LOG_LEVEL,
            format="%(asctime)s %(name)s:%(lineno)d %(levelname)s : %(message)s",
        )

    def tearDown(self):
        self.session.clean()

    def init_context(self):
        self.app = self.session.setup(Freemobilesms, mock_on_start=False, mock_on_stop=False)
        self.session.start_module(self.app)

    def test_get_module_config_hides_apikey(self):
        self.init_context()
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "secret"})

        config = self.app.get_module_config()

        self.assertEqual(config, {"userid": "useriddd", "configured": True})
        self.assertNotIn("apikey", config)

    def test_get_module_config_not_configured(self):
        self.init_context()
        self.app._get_config = Mock(return_value={"userid": None, "apikey": None})

        config = self.app.get_module_config()

        self.assertEqual(config, {"userid": None, "configured": False})

    def test_set_credentials(self):
        self.init_context()
        self.app._update_config = Mock()

        self.app.set_credentials("useriddd", "apikey")

        self.app._update_config.assert_called_with({"userid": "useriddd", "apikey": "apikey"})

    def test_set_credentials_keeps_previous_apikey(self):
        self.init_context()
        self.app._get_config = Mock(return_value={"userid": "olduserid", "apikey": "kept"})
        self.app._update_config = Mock()

        self.app.set_credentials("useriddd", "")

        self.app._update_config.assert_called_with({"userid": "useriddd"})

    def test_set_credentials_requires_apikey_when_none_stored(self):
        self.init_context()
        self.app._get_config = Mock(return_value={"userid": None, "apikey": None})

        with self.assertRaises(CommandError) as cm:
            self.app.set_credentials("useriddd", "")
        self.assertEqual(str(cm.exception), "Please fill the API key")

    def test_set_credentials_invalid_parameters(self):
        self.init_context()

        with self.assertRaises(InvalidParameter) as cm:
            self.app.set_credentials("userid", "apikey")
        self.assertEqual(str(cm.exception), "Userid must be 8 characters long")
        with self.assertRaises(MissingParameter) as cm:
            self.app.set_credentials(None, "apikey")
        self.assertEqual(str(cm.exception), 'Parameter "userid" is missing')
        with self.assertRaises(InvalidParameter) as cm:
            self.app.set_credentials("", "apikey")
        self.assertEqual(str(cm.exception), 'Parameter "userid" is invalid (specified="")')

    @responses.activate
    def test_send_sms(self):
        self.init_context()
        responses.add(
            responses.GET,
            "https://smsapi.free-mobile.fr/sendmsg?user=useriddd&pass=apikey&msg=test",
            status=200,
        )
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "apikey"})

        result = self.app.send_sms("test")

        self.assertTrue(result)

    def test_send_sms_no_credentials(self):
        self.init_context()
        self.app._get_config = Mock(return_value={"userid": None, "apikey": None})

        with self.assertRaises(CommandError) as cm:
            self.app.send_sms("test")
        self.assertEqual(str(cm.exception), "Please fill credentials first")

    @responses.activate
    def test_send_sms_invalid_response(self):
        self.init_context()
        responses.add(
            responses.GET,
            "https://smsapi.free-mobile.fr/sendmsg?user=useriddd&pass=apikey&msg=test",
            status=402,
        )
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "apikey"})

        with self.assertRaises(CommandError) as cm:
            self.app.send_sms("test")
        self.assertEqual(str(cm.exception), "SMS limit reached")

    @responses.activate
    def test_send_sms_exception(self):
        self.init_context()
        responses.add(
            responses.GET,
            "https://smsapi.free-mobile.fr/sendmsg?user=useriddd&pass=apikey&msg=test",
            body=Exception("Test error"),
            status=404,
        )
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "apikey"})

        with self.assertRaises(CommandError) as cm:
            self.app.send_sms("test")
        self.assertEqual(str(cm.exception), "Internal error (see logs)")

    @responses.activate
    def test_test(self):
        self.init_context()
        responses.add(
            responses.GET,
            "https://smsapi.free-mobile.fr/sendmsg?user=useriddd&pass=apikey&msg=Hello+this+is+Cleep",
            status=200,
        )
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "apikey"})

        result = self.app.test()

        self.assertTrue(result)

    @responses.activate
    def test_on_render(self):
        self.init_context()
        responses.add(
            responses.GET,
            "https://smsapi.free-mobile.fr/sendmsg?user=useriddd&pass=apikey&msg=Intruder+detected",
            status=200,
        )
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "apikey"})

        result = self.app.on_render("AlertProfile", {"message": "Intruder detected"})

        self.assertTrue(result)

    def test_on_render_no_credentials(self):
        self.init_context()
        self.app._get_config = Mock(return_value={"userid": None, "apikey": None})
        self.app.logger.warning = Mock()

        result = self.app.on_render("AlertProfile", {"message": "Intruder detected"})

        self.assertFalse(result)
        self.app.logger.warning.assert_called_with("Unable to send SMS because credentials are not configured")

    @responses.activate
    def test_on_render_invalid_response(self):
        self.init_context()
        responses.add(
            responses.GET,
            "https://smsapi.free-mobile.fr/sendmsg?user=useriddd&pass=apikey&msg=Intruder+detected",
            status=404,
        )
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "apikey"})

        result = self.app.on_render("AlertProfile", {"message": "Intruder detected"})

        self.assertFalse(result)

    @responses.activate
    def test_on_render_exception(self):
        self.init_context()
        responses.add(
            responses.GET,
            "https://smsapi.free-mobile.fr/sendmsg?user=useriddd&pass=apikey&msg=Intruder+detected",
            body=Exception("Test error"),
            status=404,
        )
        self.app._get_config = Mock(return_value={"userid": "useriddd", "apikey": "apikey"})

        result = self.app.on_render("AlertProfile", {"message": "Intruder detected"})

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
