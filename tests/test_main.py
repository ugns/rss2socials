import runpy
import sys
from unittest.mock import patch

import pytest

from rss2socials.__main__ import create_parser, get_version, main
from rss2socials.common.openai_utils import DEFAULT_OPENAI_MODEL


def test_get_version_includes_package_version():
    version = get_version()
    assert '%(prog)s' in version
    assert 'from' in version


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


def test_create_parser_platform_from_env(monkeypatch):
    monkeypatch.setenv('PLATFORM', 'bluesky')
    args = create_parser().parse_args(['--feed-url', 'http://example.com/feed'])
    assert args.platform == ['bluesky']


def test_create_parser_platform_env_invalid_falls_back(monkeypatch):
    monkeypatch.setenv('PLATFORM', 'not-a-platform')
    args = create_parser().parse_args(['--feed-url', 'http://example.com/feed'])
    assert args.platform == ['bluesky']


def test_create_parser_version_exits(monkeypatch, capsys):
    parser = create_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(['--version'])
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert 'from' in captured.out or 'from' in captured.err


def test_main_invokes_cli_main(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['rss2socials', '--feed-url', 'http://example.com/feed', '--openai-model', 'gpt-6-luna'])
    captured = {}

    def fake_cli_main(ctx):
        captured['ctx'] = ctx

    monkeypatch.setattr('rss2socials.__main__.cli_main', fake_cli_main)
    main()
    assert captured['ctx'].feed_url == 'http://example.com/feed'
    assert captured['ctx'].openai_model == 'gpt-6-luna'


def test_main_logs_cli_errors(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['rss2socials', '--feed-url', 'http://example.com/feed'])

    def raise_error(ctx):
        raise RuntimeError('boom')

    monkeypatch.setattr('rss2socials.__main__.cli_main', raise_error)
    with patch('rss2socials.__main__.logging.error') as mock_error:
        main()
    mock_error.assert_called()
    assert 'boom' in str(mock_error.call_args)


def test_module_entrypoint_runs_main(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['rss2socials', '--feed-url', 'http://example.com/feed'])
    sys.modules.pop('rss2socials.__main__', None)
    with patch('rss2socials.cli.cli_main') as mock_cli_main:
        runpy.run_module('rss2socials.__main__', run_name='__main__')
    mock_cli_main.assert_called_once()
