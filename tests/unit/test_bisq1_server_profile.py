from pathlib import Path

import yaml

from localize.source_identical_acceptance import is_accepted_source_identical
from localize.translation_quality_gate import load_quality_gate_config


PROFILE = Path(__file__).resolve().parents[2] / "profiles" / "bisq1" / "config.yaml"


def test_bisq1_server_accepts_reviewed_labels_and_keeps_headings_localizable():
    config = yaml.safe_load(PROFILE.read_text(encoding="utf-8"))
    policy = load_quality_gate_config(str(PROFILE))[0].accepted_source_identical_translations
    locales = {item["code"] for item in config["supported_locales"]}
    assert len(locales) == 15
    assert config["run_safeguards"]["max_requests_per_24h"] == 1000
    for locale in locales:
        assert is_accepted_source_identical(locale, "USDT_ERC20_SHORT", "USDT (ERC-20)",
                                            "USDT (ERC-20)", policy)
        assert is_accepted_source_identical(locale, "USDG_SPL", "Global Dollar (USDG, Solana SPL)",
                                            "Global Dollar (USDG, Solana SPL)", policy)
        assert not is_accepted_source_identical(locale, "USDT_ERC20_SHORT", "Send USDT (ERC-20)",
                                                "Send USDT (ERC-20)", policy)
        assert not is_accepted_source_identical(locale, "popup.newPaymentMethods.stablecoin.coins",
                                                "Coins", "Coins", policy)
        assert is_accepted_source_identical(locale, "payment.stablecoin.coin", "Stablecoin",
                                            "Stablecoin", policy) == (locale == "de")
