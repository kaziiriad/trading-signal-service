import pytest

from app.core.signal_parser import ParseError, parse_signal
from app.models.signal import ParsedSignal


class TestSignalParser:
    """Tests for signal parser."""

    def test_parse_valid_buy_signal_with_price(self):
        """Test parsing valid BUY signal with entry price."""
        raw = """BUY EURUSD @1.0860

SL 1.0850
TP 1.0890"""
        result = parse_signal(raw)

        assert isinstance(result, ParsedSignal)
        assert result.action == "BUY"
        assert result.instrument == "EURUSD"
        assert result.entry_price == 1.0860
        assert result.stop_loss == 1.0850
        assert result.take_profit == 1.0890

    def test_parse_valid_buy_signal_without_price(self):
        """Test parsing valid BUY signal without entry price."""
        raw = """BUY EURUSD

SL 1.0850
TP 1.0890"""
        result = parse_signal(raw)

        assert result.action == "BUY"
        assert result.instrument == "EURUSD"
        assert result.entry_price is None
        assert result.stop_loss == 1.0850
        assert result.take_profit == 1.0890

    def test_parse_valid_sell_signal(self):
        """Test parsing valid SELL signal."""
        raw = """SELL GBPJPY @145.50

SL 146.00
TP 144.50"""
        result = parse_signal(raw)

        assert result.action == "SELL"
        assert result.instrument == "GBPJPY"
        assert result.entry_price == 145.50
        assert result.stop_loss == 146.00
        assert result.take_profit == 144.50

    def test_parse_case_insensitive(self):
        """Test parsing is case insensitive."""
        raw = """buy eurusd @1.0860

sl 1.0850
tp 1.0890"""
        result = parse_signal(raw)

        assert result.action == "BUY"  # Uppercased
        assert result.instrument == "EURUSD"  # Uppercased

    def test_parse_with_colon_separator(self):
        """Test parsing with colon separators for SL/TP."""
        raw = """BUY EURUSD @1.0860

SL: 1.0850
TP: 1.0890"""
        result = parse_signal(raw)

        assert result.stop_loss == 1.0850
        assert result.take_profit == 1.0890

    def test_parse_empty_signal(self):
        """Test parsing empty signal raises error."""
        with pytest.raises(ParseError) as exc:
            parse_signal("")

        assert "Empty signal" in str(exc.value)

    def test_parse_whitespace_only_signal(self):
        """Test parsing whitespace-only signal raises error."""
        with pytest.raises(ParseError) as exc:
            parse_signal("   \n\n  \t  ")

        assert "Empty signal" in str(exc.value)

    def test_parse_missing_lines(self):
        """Test parsing signal with missing lines raises error."""
        raw = "BUY EURUSD\nSL 1.0850"  # Missing TP

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "at least 3 lines" in str(exc.value)

    def test_parse_invalid_action_not_buy_or_sell(self):
        """Test parsing signal with invalid action raises error."""
        raw = """INVALID EURUSD

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)

    def test_parse_invalid_action_hold(self):
        """Test parsing signal with HOLD as action raises error."""
        raw = """HOLD EURUSD

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)

    def test_parse_missing_sl(self):
        """Test parsing signal without SL raises error."""
        raw = """BUY EURUSD @1.0860

UNKNOWN LINE 1
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        # Either Unknown line error or Missing SL error is acceptable
        assert "Unknown line" in str(exc.value) or "Missing stop loss" in str(exc.value)

    def test_parse_missing_tp(self):
        """Test parsing signal without TP raises error."""
        raw = """BUY EURUSD @1.0860

SL 1.0850
UNKNOWN LINE 2"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        # Either Unknown line error or Missing TP error is acceptable
        assert "Unknown line" in str(exc.value) or "Missing take profit" in str(exc.value)

    def test_parse_with_extra_blank_lines(self):
        """Test parsing signal with extra blank lines."""
        raw = """BUY EURUSD @1.0860


SL 1.0850

TP 1.0890"""
        result = parse_signal(raw)

        assert result.action == "BUY"
        assert result.stop_loss == 1.0850
        assert result.take_profit == 1.0890

    def test_parse_unknown_line(self):
        """Test parsing signal with unknown line raises error."""
        raw = """BUY EURUSD @1.0860

SL 1.0850
UNKNOWN LINE
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Unknown line" in str(exc.value)

    def test_parse_instrument_uppercased(self):
        """Test that instrument is normalized to uppercase."""
        raw = """buy eurusd @1.0860

sl 1.0850
tp 1.0890"""
        result = parse_signal(raw)

        assert result.instrument == "EURUSD"

    def test_parse_price_with_many_decimals(self):
        """Test parsing price with 5 decimal places."""
        raw = """BUY EURUSD @1.08601

SL 1.08501
TP 1.08901"""
        result = parse_signal(raw)

        assert result.entry_price == 1.08601
        assert result.stop_loss == 1.08501
        assert result.take_profit == 1.08901

    # AGGRESSIVE TESTS - Edge cases

    def test_parse_invalid_action_number(self):
        """Test parsing signal with numeric action raises error."""
        raw = """123 EURUSD

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)

    def test_parse_missing_instrument(self):
        """Test parsing signal with missing instrument raises error."""
        raw = """BUY

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)

    def test_parse_instrument_too_short(self):
        """Test parsing signal with 1-char instrument raises error."""
        raw = """BUY X

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)

    def test_parse_instrument_too_long(self):
        """Test parsing signal with 11-char instrument raises error."""
        raw = """BUY VERYLONGPAIR

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)

    def test_parse_instrument_with_numbers_fails(self):
        """Test parsing signal with numeric instrument fails."""
        raw = """BUY BTC123 @50000

SL 49000
TP 51000"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        # Regex only allows letters
        assert "Invalid signal format" in str(exc.value)

    def test_parse_sl_with_spaces(self):
        """Test parsing SL with extra spaces."""
        raw = """BUY EURUSD @1.0860

SL     1.0850
TP 1.0890"""
        result = parse_signal(raw)

        assert result.stop_loss == 1.0850

    def test_parse_tp_with_spaces(self):
        """Test parsing TP with extra spaces."""
        raw = """BUY EURUSD @1.0860

SL 1.0850
TP     1.0890"""
        result = parse_signal(raw)

        assert result.take_profit == 1.0890

    def test_parse_sltp_lowercase_works(self):
        """Test parsing sl/tp in lowercase."""
        raw = """BUY EURUSD @1.0860

sl 1.0850
tp 1.0890"""
        result = parse_signal(raw)

        assert result.stop_loss == 1.0850
        assert result.take_profit == 1.0890

    def test_parse_sltp_mixed_case_works(self):
        """Test parsing Sl/Tp in mixed case."""
        raw = """BUY EURUSD @1.0860

Sl 1.0850
Tp 1.0890"""
        result = parse_signal(raw)

        assert result.stop_loss == 1.0850
        assert result.take_profit == 1.0890

    def test_parse_price_zero_works(self):
        """Test parsing zero price works (edge case)."""
        raw = """BUY EURUSD @0

SL 0
TP 0"""

        # Zero prices are technically valid floats
        # (validation happens later for > 0)
        result = parse_signal(raw)

        assert result.entry_price == 0
        assert result.stop_loss == 0
        assert result.take_profit == 0

    def test_parse_negative_price_works(self):
        """Test parsing negative price works (edge case)."""
        raw = """BUY EURUSD @-1.0860

SL -1.0850
TP -1.0890"""

        # Negative prices parse as floats
        # (validation for positive happens later)
        result = parse_signal(raw)

        assert result.entry_price == -1.0860
        assert result.stop_loss == -1.0850
        assert result.take_profit == -1.0890

    def test_parse_multiple_spaces_between_tokens(self):
        """Test parsing with multiple spaces between tokens."""
        raw = """BUY     EURUSD     @1.0860

SL     1.0850
TP     1.0890"""
        result = parse_signal(raw)

        assert result.action == "BUY"
        assert result.instrument == "EURUSD"
        assert result.entry_price == 1.0860

    def test_parse_sl_before_tp(self):
        """Test parsing with SL before TP (normal order)."""
        raw = """BUY EURUSD @1.0860

SL 1.0850
TP 1.0890"""
        result = parse_signal(raw)

        assert result.stop_loss == 1.0850
        assert result.take_profit == 1.0890

    def test_parse_tp_before_sl(self):
        """Test parsing with TP before SL (reverse order)."""
        raw = """BUY EURUSD @1.0860

TP 1.0890
SL 1.0850"""
        result = parse_signal(raw)

        assert result.take_profit == 1.0890
        assert result.stop_loss == 1.0850

    def test_parse_action_only_buy(self):
        """Test parsing BUY action specifically."""
        raw = """BUY EURUSD

SL 1.0850
TP 1.0890"""
        result = parse_signal(raw)

        assert result.action == "BUY"

    def test_parse_action_only_sell(self):
        """Test parsing SELL action specifically."""
        raw = """SELL EURUSD

SL 1.0850
TP 1.0890"""
        result = parse_signal(raw)

        assert result.action == "SELL"

    def test_parse_sl_dash_separator_fails(self):
        """Test parsing SL with dash separator fails."""
        raw = """BUY EURUSD @1.0860

SL-1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Unknown line" in str(exc.value)

    def test_parse_duplicate_sl_lines(self):
        """Test parsing duplicate SL lines uses last one (last-write-wins)."""
        raw = """BUY EURUSD @1.0860

SL 1.0850
SL 1.0840
TP 1.0890"""
        result = parse_signal(raw)

        # Last SL is used (last-write-wins)
        assert result.stop_loss == 1.0840

    def test_parse_raw_text_preserved_in_error(self):
        """Test that raw_text is preserved in ParseError."""
        raw = "INVALID SIGNAL"
        try:
            parse_signal(raw)
            pytest.fail("Should have raised ParseError")
        except ParseError as e:
            assert e.raw_text == raw

    def test_parse_action_close_to_buy_fails(self):
        """Test parsing action 'BY' instead of 'BUY' fails."""
        raw = """BY EURUSD

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)

    def test_parse_action_close_to_sell_fails(self):
        """Test parsing action 'SEL' instead of 'SELL' fails."""
        raw = """SEL EURUSD

SL 1.0850
TP 1.0890"""

        with pytest.raises(ParseError) as exc:
            parse_signal(raw)

        assert "Invalid signal format" in str(exc.value)