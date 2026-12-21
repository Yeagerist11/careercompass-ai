import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction


@pytest.mark.django_db
def test_custom_user_normalizes_email_and_hashes_password():
    users = get_user_model().objects
    user = users.create_user("  Sample@EXAMPLE.invalid  ", "synthetic-password-123", display_name="Sample")
    assert user.email == "sample@example.invalid"
    assert user.check_password("synthetic-password-123")
    assert user.password != "synthetic-password-123"
    with pytest.raises(IntegrityError), transaction.atomic():
        users.create_user("SAMPLE@example.invalid", display_name="Duplicate")
