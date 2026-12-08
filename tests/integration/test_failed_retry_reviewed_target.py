"""Replay bisq-mobile#1811: a reviewed fix of a failed key must survive the next run."""
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from localize import translate_localization_files as pipeline

KEY = "mobile.networkInfo.connect.topology.connectedVia"
SOURCE = "You are connected via"
FAILED_OUTPUT = "आप इसके माध्यम से जुड़े हैं"
REVIEWED = "आप निम्न के माध्यम से जुड़े हैं"


@pytest.mark.asyncio
async def test_reviewed_fix_of_failed_key_is_not_retranslated(integration_test_environment, tmp_path, monkeypatch):
    """The ledger still marks the key failed, but a human replaced the failed output."""
    env = integration_test_environment
    filename = "app_hi.properties"
    content = f"{KEY}={REVIEWED}\n"
    Path(env["input_folder"], "app.properties").write_text(f"{KEY}={SOURCE}\n")
    Path(env["translation_queue_folder"], filename).write_text(content, encoding="utf-8")
    ledger_path = str(tmp_path / "ledger.json")
    for name, value in {
        "LANGUAGE_CODES": {"hi": "Hindi"}, "NAME_TO_CODE": {"hindi": "hi"},
        "PRECOMPUTED_STYLE_RULES_TEXT": {"hi": ""}, "BRAND_GLOSSARY": [],
        "TRANSLATION_KEY_LEDGER_FILE_PATH": ledger_path, "TRANSLATION_MEMORY_ENABLED": False,
        "DRY_RUN": False,
    }.items():
        monkeypatch.setattr(pipeline, name, value)
    monkeypatch.setattr(pipeline, "get_working_tree_changed_keys", lambda *args: set())
    ledger = pipeline.build_file_key_ledger({KEY: SOURCE}, {KEY: FAILED_OUTPUT}, failed_keys={KEY})
    pipeline.save_translation_key_ledger(ledger_path, {filename: ledger})
    provider = MagicMock()
    provider.format_estimate.return_value = "estimate"
    monkeypatch.setattr(pipeline, "MODEL_PROVIDER", provider)
    translate_mock = AsyncMock(return_value=(0, FAILED_OUTPUT, True))
    monkeypatch.setattr(pipeline, "translate_text_async", translate_mock)
    monkeypatch.setattr(pipeline, "holistic_review_async", AsyncMock(return_value={}))

    await pipeline.process_translation_queue(
        env["translation_queue_folder"], env["translated_queue_folder"], env["mock_glossary_path_resolved"],
    )

    translate_mock.assert_not_awaited()
    assert Path(env["translation_queue_folder"], filename).read_text(encoding="utf-8") == content
    result_ledger = pipeline.load_translation_key_ledger(ledger_path)[filename][KEY]
    assert result_ledger == {
        "source_hash": pipeline.compute_ledger_hash(SOURCE),
        "target_hash": pipeline.compute_ledger_hash(REVIEWED),
    }
