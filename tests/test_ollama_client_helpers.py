from ai.client import _message_content, _parse_json_content


class Message:
    content = '{"products": []}'


class Response:
    message = Message()


def test_message_content_reads_ollama_response_object():
    assert _message_content(Response()) == '{"products": []}'


def test_parse_json_content_reads_plain_json():
    assert _parse_json_content('{"products": []}') == {"products": []}


def test_parse_json_content_reads_markdown_fenced_json():
    assert _parse_json_content('```json\n{"products": []}\n```') == {"products": []}
