import pytest
from unittest.mock import patch, MagicMock
from rss2socials.common import openai_utils


# --- validate_openai_env ---
def test_validate_openai_env_ok(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-test')
    openai_utils.validate_openai_env()  # Should not raise


def test_validate_openai_env_raises(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    with pytest.raises(EnvironmentError):
        openai_utils.validate_openai_env()


# --- resolve_openai_model ---
def test_resolve_openai_model_default(monkeypatch):
    monkeypatch.delenv('OPENAI_MODEL', raising=False)
    assert openai_utils.resolve_openai_model() == openai_utils.DEFAULT_OPENAI_MODEL


def test_resolve_openai_model_from_env(monkeypatch):
    monkeypatch.setenv('OPENAI_MODEL', 'gpt-6-luna')
    assert openai_utils.resolve_openai_model() == 'gpt-6-luna'


def test_resolve_openai_model_explicit_overrides_env(monkeypatch):
    monkeypatch.setenv('OPENAI_MODEL', 'gpt-6-luna')
    assert openai_utils.resolve_openai_model(' gpt-6.2-sol ') == 'gpt-6.2-sol'


def test_resolve_openai_model_blank_values_fall_back(monkeypatch):
    monkeypatch.setenv('OPENAI_MODEL', '   ')
    assert openai_utils.resolve_openai_model('  ') == openai_utils.DEFAULT_OPENAI_MODEL


# --- generate_summary ---
def make_openai_mock(output_text):
    mock_resp = MagicMock()
    mock_resp.output_text = output_text
    mock_client = MagicMock()
    mock_client.responses.create.return_value = mock_resp
    return mock_client


def make_openai_mock_none_response():
    mock_client = MagicMock()
    mock_client.responses.create.return_value = None
    return mock_client


@patch('rss2socials.common.openai_utils.OpenAI')
@patch('rss2socials.common.openai_utils.grapheme')
def test_generate_summary_within_limit(mock_grapheme, mock_openai, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-test')
    monkeypatch.delenv('OPENAI_MODEL', raising=False)
    mock_openai.return_value = make_openai_mock('Short summary')
    mock_grapheme.length.return_value = 10
    result = openai_utils.generate_summary('Bluesky', 'http://x', max_graphemes=20)
    assert result == 'Short summary'
    mock_openai.return_value.responses.create.assert_called()
    assert mock_openai.return_value.responses.create.call_args.kwargs['model'] == openai_utils.DEFAULT_OPENAI_MODEL


@patch('rss2socials.common.openai_utils.OpenAI')
@patch('rss2socials.common.openai_utils.grapheme')
def test_generate_summary_uses_env_model(mock_grapheme, mock_openai, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-test')
    monkeypatch.setenv('OPENAI_MODEL', 'gpt-6-luna')
    mock_openai.return_value = make_openai_mock('Short summary')
    mock_grapheme.length.return_value = 10
    result = openai_utils.generate_summary('Bluesky', 'http://x', max_graphemes=20)
    assert result == 'Short summary'
    assert mock_openai.return_value.responses.create.call_args.kwargs['model'] == 'gpt-6-luna'


@patch('rss2socials.common.openai_utils.OpenAI')
@patch('rss2socials.common.openai_utils.grapheme')
def test_generate_summary_uses_explicit_model(mock_grapheme, mock_openai, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-test')
    monkeypatch.setenv('OPENAI_MODEL', 'gpt-6-luna')
    mock_openai.return_value = make_openai_mock('Short summary')
    mock_grapheme.length.return_value = 10
    result = openai_utils.generate_summary('Bluesky', 'http://x', max_graphemes=20, model='gpt-6.2-sol')
    assert result == 'Short summary'
    assert mock_openai.return_value.responses.create.call_args.kwargs['model'] == 'gpt-6.2-sol'


@patch('rss2socials.common.openai_utils.OpenAI')
@patch('rss2socials.common.openai_utils.grapheme')
def test_generate_summary_content_not_suitable(mock_grapheme, mock_openai, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-test')
    mock_openai.return_value = make_openai_mock('Content not suitable for posting')
    result = openai_utils.generate_summary('Bluesky', 'http://x')
    assert result is None


@patch('rss2socials.common.openai_utils.OpenAI')
@patch('rss2socials.common.openai_utils.grapheme')
def test_generate_summary_too_long_truncate(mock_grapheme, mock_openai, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-test')
    mock_openai.return_value = make_openai_mock('A' * 50)
    mock_grapheme.length.return_value = 50
    mock_grapheme.graphemes.return_value = ['A'] * 50
    result = openai_utils.generate_summary('Bluesky', 'http://x', max_graphemes=10, max_retries=2)
    assert result == 'A' * 10


@patch('rss2socials.common.openai_utils.OpenAI')
@patch('rss2socials.common.openai_utils.grapheme')
def test_generate_summary_no_output(mock_grapheme, mock_openai, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-test')
    mock_openai.return_value = make_openai_mock_none_response()
    mock_grapheme.length.return_value = 0
    mock_grapheme.graphemes.return_value = []
    with pytest.raises(RuntimeError):
        openai_utils.generate_summary('Bluesky', 'http://x', max_graphemes=10, max_retries=1)
