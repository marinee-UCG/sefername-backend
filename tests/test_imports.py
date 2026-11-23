import io
import zipfile

import pytest

from app.services.sea_service_import import MAX_UNPACKED_BYTES, ImportFormatError, parse_sea_service


def zip_bomb(unpacked_bytes):
    """An "xlsx" small on the wire that unpacks to a lot: zeros compress about a thousand to one."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/sharedStrings.xml", b"0" * unpacked_bytes)
    return buffer.getvalue()


def test_a_file_that_unpacks_too_big_is_refused_before_it_is_read():
    content = zip_bomb(MAX_UNPACKED_BYTES + 1)
    assert len(content) < 1024 * 1024  # under the 10 MB upload limit by far
    with pytest.raises(ImportFormatError, match="too large"):
        parse_sea_service(content)


def test_a_file_with_thousands_of_parts_is_refused():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for i in range(1001):
            archive.writestr(f"xl/part{i}.xml", "")
    with pytest.raises(ImportFormatError, match="too large"):
        parse_sea_service(buffer.getvalue())


def test_not_an_excel_file_is_still_a_plain_format_error():
    with pytest.raises(ImportFormatError, match="could not be read"):
        parse_sea_service(b"just text, not a zip")
