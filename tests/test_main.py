from rss2socials.__main__ import create_parser
from rss2socials.common.openai_utils import DEFAULT_OPENAI_MODEL


def test_create_parser_openai_model_default(monkeypatch):
    monkeypatch.delenv('OPENAI_MODEL', raising=False)
    monkeypatch.setenv('FEED_URL', 'http://example.com/feed')
    args = create_parser().parse_args(['--feed-url', 'http://example.com/feed'])
    assert args.openai_model == DEFAULT_OPENAI_MODEL


def test_create_parser_openai_model_from_env(monkeypatch):
    monkeypatch.setenv('OPENAI_MODEL', 'gpt-6-luna')
    monkeypatch.setenv('FEED_URL', 'http://example.com/feed')
    args = create_parser().parse_args(['--feed-url', 'http://example.com/feed'])
    assert args.openai_model == 'gpt-6-luna'


def test_create_parser_openai_model_cli_overrides_env(monkeypatch):
    monkeypatch.setenv('OPENAI_MODEL', 'gpt-6-luna')
    monkeypatch.setenv('FEED_URL', 'http://example.com/feed')
    args = create_parser().parse_args(['--feed-url', 'http://example.com/feed', '--openai-model', 'gpt-6.2-sol'])
    assert args.openai_model == 'gpt-6.2-sol'
