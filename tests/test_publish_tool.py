import pytest
from tools.publish_quiz import publish_quiz


def test_publish_works_when_approved():
    assert publish_quiz({"approval_status": "approved"}) == {"quiz_published": True}


def test_publish_blocked_when_rejected():
    with pytest.raises(PermissionError):
        publish_quiz({"approval_status": "rejected"})


def test_publish_blocked_when_pending():
    with pytest.raises(PermissionError):
        publish_quiz({"approval_status": "pending"})