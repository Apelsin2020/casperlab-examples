import unittest
from unittest.mock import Mock

from examples.manage import manage


class Manage(unittest.TestCase):
    def test_preview(self):
        client = Mock()
        client.vps.get.return_value = {"id": 3, "status": "running"}
        client.services.cancel_preview.return_value = {"cancellable": True, "refund": 15}
        client.services.get.return_value = {"auto_renew": False}
        for action in ["renew-on", "cancel", "delete-vm"]:
            self.assertIn("Preview", manage(client, action, 3))
            with self.assertRaises(ValueError):
                manage(client, action, 3, True, 4)
        client.services.cancel.assert_not_called()
        client.services.set_auto_renew.assert_not_called()
        client.vps.delete.assert_not_called()

    def test_cancel(self):
        client = Mock()
        client.services.cancel_preview.return_value = {"cancellable": False}
        with self.assertRaises(ValueError):
            manage(client, "cancel", 2, True, 2)
        client.services.cancel.assert_not_called()
        client.services.cancel_preview.return_value = {"cancellable": True}
        client.services.cancel.return_value = {"message": "ok"}
        self.assertEqual(manage(client, "cancel", 2, True, 2), "ok")
        client.services.cancel.assert_called_once_with(2, confirm_id=2)
