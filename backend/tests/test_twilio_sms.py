import os
import unittest
from unittest.mock import patch

from app.services.notify import send_sms


class TwilioSmsTests(unittest.TestCase):
    @patch.dict(os.environ, {
        "TWILIO_ACCOUNT_SID": "ACtestaccount",
        "TWILIO_AUTH_TOKEN": "test-auth-token",
        "TWILIO_FROM": "+15005550006",
        "DEV_MODE": "0",
    }, clear=True)
    @patch("twilio.rest.Client")
    def test_sends_to_indian_number_using_account_auth(self, client_class):
        client = client_class.return_value
        client.messages.create.return_value.sid = "SMtestmessage"

        result = send_sms("9000000099", "Your KhetSe OTP is 123456")

        client_class.assert_called_once_with("ACtestaccount", "test-auth-token")
        client.messages.create.assert_called_once_with(
            to="+919000000099",
            from_="+15005550006",
            body="Your KhetSe OTP is 123456",
        )
        self.assertEqual(result, "SMtestmessage")

    @patch.dict(os.environ, {
        "TWILIO_ACCOUNT_SID": "ACtestaccount",
        "TWILIO_API_KEY_SID": "SKtestkey",
        "TWILIO_API_KEY_SECRET": "test-api-secret",
        "TWILIO_MESSAGING_SERVICE_SID": "MGtestservice",
        "DEV_MODE": "0",
    }, clear=True)
    @patch("twilio.rest.Client")
    def test_sends_using_api_key_and_messaging_service(self, client_class):
        client = client_class.return_value
        client.messages.create.return_value.sid = "SMtestmessage"

        send_sms("+919000000099", "Order update")

        client_class.assert_called_once_with(
            "SKtestkey",
            "test-api-secret",
            account_sid="ACtestaccount",
        )
        client.messages.create.assert_called_once_with(
            to="+919000000099",
            messaging_service_sid="MGtestservice",
            body="Order update",
        )

    @patch.dict(os.environ, {
        "TWILIO_ACCOUNT_SID": "ACtestaccount",
        "TWILIO_AUTH_TOKEN": "test-auth-token",
        "DEV_MODE": "0",
    }, clear=True)
    def test_requires_a_configured_sender_in_production(self):
        with self.assertRaisesRegex(RuntimeError, "exactly one Twilio sender"):
            send_sms("9000000099", "OTP")


if __name__ == "__main__":
    unittest.main()
