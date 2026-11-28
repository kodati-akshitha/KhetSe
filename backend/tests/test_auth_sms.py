import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Otp, User
from app.routers.auth import request_otp
from app.schemas import OtpRequestIn


class AuthSmsTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine)()
        self.user = User(
            role="customer",
            name="Test customer",
            phone="9000000099",
            email="customer@example.test",
            place="Test town",
        )
        self.db.add(self.user)
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    @patch.dict(os.environ, {"DEV_MODE": "1", "DEV_OTP_CODE": "123456"}, clear=True)
    @patch("app.routers.auth.send_sms")
    def test_fixed_dev_otp_bypasses_sms_provider(self, send_sms):
        result = request_otp(
            OtpRequestIn(phone=self.user.phone, role=self.user.role),
            self.db,
        )

        self.assertEqual(result, {"message": "OTP sent", "dev_otp": "123456"})
        self.assertEqual(self.db.query(Otp).one().code, "123456")
        send_sms.assert_not_called()

    @patch.dict(os.environ, {"DEV_MODE": "0", "DEV_OTP_CODE": "123456"}, clear=True)
    @patch("app.routers.auth.secrets.randbelow", return_value=0)
    @patch("app.routers.auth.send_sms", return_value="SMtestmessage")
    def test_fixed_dev_otp_is_ignored_outside_dev_mode(self, send_sms, randbelow):
        result = request_otp(
            OtpRequestIn(phone=self.user.phone, role=self.user.role),
            self.db,
        )

        self.assertEqual(result, {"message": "OTP sent"})
        self.assertEqual(self.db.query(Otp).one().code, "100000")
        send_sms.assert_called_once()

    @patch.dict(os.environ, {"DEV_MODE": "1"}, clear=True)
    @patch("app.routers.auth.send_sms", return_value="SMtestmessage")
    def test_real_sms_does_not_return_otp_to_client(self, send_sms):
        result = request_otp(
            OtpRequestIn(phone=self.user.phone, role=self.user.role),
            self.db,
        )

        self.assertEqual(result, {"message": "OTP sent"})
        self.assertEqual(len(self.db.query(Otp).one().code), 6)
        send_sms.assert_called_once()

    @patch.dict(os.environ, {"DEV_MODE": "0"}, clear=True)
    @patch("app.routers.auth.send_sms", side_effect=RuntimeError("SMS delivery failed"))
    def test_sms_failure_returns_error_and_invalidates_otp(self, send_sms):
        with self.assertRaises(HTTPException) as raised:
            request_otp(
                OtpRequestIn(phone=self.user.phone, role=self.user.role),
                self.db,
            )

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(self.db.query(Otp).count(), 0)
        send_sms.assert_called_once()


if __name__ == "__main__":
    unittest.main()
