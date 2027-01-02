
from pathlib import Path

from django.core.exceptions import ValidationError

from apps.files.models import File


def validate_file_extension(uploaded_file, allowed_extensions=None):
    """
    Check whether an uploaded file has an allowed extension.
    """

    if allowed_extensions is None:
        allowed_extensions = File.ALLOWED_EXTENSIONS

    extension = Path(uploaded_file.name).suffix.lower()

    if extension not in allowed_extensions:
        raise ValidationError(
            f"{uploaded_file.name} is not a supported file type."
        )

    return uploaded_file


def validate_file_size(uploaded_file, max_size=None):
    """
    Check the size of one uploaded file.
    """

    if max_size is not None and uploaded_file.size > max_size:
        raise ValidationError(
            f"{uploaded_file.name} exceeds the allowed file size."
        )

    return uploaded_file


def validate_file_count(uploaded_files, max_files=None):
    """
    Check the number of uploaded files.
    """

    if max_files is None:
        max_files = File.MAX_FILES

    if len(uploaded_files) > max_files:
        raise ValidationError(
            f"You can upload a maximum of {max_files} files."
        )

    return uploaded_files


def validate_total_file_size(uploaded_files, max_total_size=None):
    """
    Check the combined size of uploaded files.
    """

    if max_total_size is None:
        max_total_size = File.MAX_TOTAL_SIZE

    total_size = sum(
        uploaded_file.size
        for uploaded_file in uploaded_files
    )

    if total_size > max_total_size:
        raise ValidationError(
            "The total file size cannot exceed "
            f"{max_total_size // (1024 * 1024)} MB."
        )

    return uploaded_files


def validate_uploaded_files(
    uploaded_files,
    allowed_extensions=None,
    max_files=None,
    max_total_size=None,
    max_file_size=None,
):
    """
    Apply common validation to a group of uploaded files.

    Limits can be customised by each activity.
    """

    uploaded_files = list(uploaded_files)

    validate_file_count(
        uploaded_files,
        max_files=max_files,
    )

    validate_total_file_size(
        uploaded_files,
        max_total_size=max_total_size,
    )

    for uploaded_file in uploaded_files:

        validate_file_extension(
            uploaded_file,
            allowed_extensions=allowed_extensions,
        )

        validate_file_size(
            uploaded_file,
            max_size=max_file_size,
        )

    return uploaded_files
