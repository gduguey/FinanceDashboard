from decimal import Decimal
import pytest

from accounting.importers.paystub import parse_earnings_statement_text

# A hand-constructed sample using the generic label text this module's
# regexes look for — not a real paystub. If your actual paystub uses
# different wording, adjust the patterns in `importers/paystub.py`
# to match.
SAMPLE_STATEMENT_TEXT = """
Acme Corp Earnings Statement
Pay Date: 06/30/2026
Gross Pay: $4,000.00
Total Taxes: $800.00
Net Pay: $3,200.00

Direct Deposit
Checking ending in 9579 $3,000.00
Reimbursement ending in 9579 $200.00
"""


def test_parse_earnings_statement_text_reads_the_totals() -> None:
    statement = parse_earnings_statement_text(SAMPLE_STATEMENT_TEXT)
    assert statement.gross_pay == Decimal("4000.0")
    assert statement.taxes_withheld == Decimal("800.0")
    assert statement.net_pay == Decimal("3200.0")
    assert statement.pay_date.date().isoformat() == "2026-06-30"


def test_parse_earnings_statement_text_reads_every_deposit_line() -> None:
    statement = parse_earnings_statement_text(SAMPLE_STATEMENT_TEXT)
    assert len(statement.deposits) == 2
    amounts = sorted(deposit.amount for deposit in statement.deposits)
    assert amounts == [Decimal("200.0"), Decimal("3000.0")]
    assert all(deposit.account_last4 == "9579" for deposit in statement.deposits)


def test_parse_earnings_statement_text_defaults_missing_taxes_to_zero() -> None:
    text = "Pay Date: 06/30/2026\nGross Pay: $100.00\nNet Pay: $100.00\nChecking ending in 1234 $100.00\n"
    statement = parse_earnings_statement_text(text)
    assert statement.taxes_withheld == Decimal("0.0")


def test_parse_earnings_statement_text_raises_naming_whats_missing() -> None:
    with pytest.raises(ValueError, match="gross pay"):
        parse_earnings_statement_text("Net Pay: $100.00\nPay Date: 06/30/2026\n")


def test_parse_earnings_statement_text_raises_when_no_deposit_line_found() -> None:
    with pytest.raises(ValueError, match="deposit"):
        parse_earnings_statement_text("Pay Date: 06/30/2026\nGross Pay: $100.00\nNet Pay: $100.00\n")


# Made-up text in the layout of a Gusto-style "Earnings Statement" paystub:
# textual pay date, "( . . . XXXX)"-style deposit lines split across two
# accounts, and a reimbursements section with both real and $0.00
# (YTD-only) line items.
REAL_PAYSTUB_TEXT = (
    "Company Employee\nEarnings Statement\nAcme Inc. Alex Sample\n100 Main St XXX-XX-0000\n"
    "Springfield, MA 01101 1 Elm St\nPay period: Jun 1, 2026 - Jun 15, 2026 Pay Day: Jun 15, 2026 555-010-0000 Apt 2\n"
    "SoFi HYSA ( . . . 3680): $1,000.00 Trace ID: 000000000000001 Springfield, MA 01103\n"
    "Chase Checking Alex ( . . . 9579): $1,800.00 Trace ID:\n000000000000002\n"
    "Employee Gross Earnings\nDescription Rate Hours Current Year To Date\n"
    "Regular Hours | Salaried $34.62 86.666667 $3,000.00 $30,000.00\nPaid Holidays $1,000.00\nTime Off $500.00\n"
    "Sick $34.62\nTotals 86.666667 $3,000.00 $31,534.62\nEmployee Taxes Withheld Employer Tax\n"
    "Employee Tax Current Year To Date Company Tax Current Year To Date\n"
    "Federal Income Tax $450.00 $4,500.00 MA Unemployment Insurance Tax $0.00 $200.00\n"
    "MA Withholding Tax $120.00 $1,200.00 MA Workforce Training Tax $0.00 $5.00\n"
    "Massachusetts Paid Family Leave - Employee $12.00 $120.00\nMassachusetts Paid Medical Leave - Employee $18.00 $180.00\n"
    "Employee Deductions\nDescription Type Current Year To Date\nNone - $0.00 $0.00\n"
    "Employer Contributions\nDescription Type Current Year To Date\nNone - $0.00 $0.00\n"
    "Summary\nDescription Current Year To Date\nGross Earnings $3,000.00 $31,534.62\n"
    "Pre-Tax Deductions/Contributions $0.00 $0.00\nTaxes $600.00 $6,000.00\n"
    "Post-Tax Deductions/Contributions $0.00 $0.00\nNet Pay $2,400.00 $25,534.62\n"
    "Total Reimbursements $400.00 $1,500.00\nQSEHRA $250.00 $1,000.00\n"
    "Various travel expenses 2/13-3/6 $0.00 $50.00\nStanding desk purchase $0.00 $100.00\n"
    "Late-night meal reimbursement - 6/3/26 $20.00 $20.00\n"
    "Conference registration (Reimbursement #7) $130.00 $130.00\nOne time reimbursement $0.00 $200.00\n"
    "Check Amount $2,800.00 $27,034.62\nTotal Hours Worked 86.666667 900.00\n"
)


def test_parse_earnings_statement_text_reads_a_real_gusto_style_paystub() -> None:
    statement = parse_earnings_statement_text(REAL_PAYSTUB_TEXT)
    assert statement.gross_pay == Decimal("3000.00")
    assert statement.taxes_withheld == Decimal("600.00")
    assert statement.net_pay == Decimal("2400.00")
    assert statement.pay_date.date().isoformat() == "2026-06-15"


def test_parse_earnings_statement_text_reads_deposits_split_across_two_accounts() -> None:
    statement = parse_earnings_statement_text(REAL_PAYSTUB_TEXT)
    assert len(statement.deposits) == 2
    by_last4 = {deposit.account_last4: deposit.amount for deposit in statement.deposits}
    assert by_last4["3680"] == Decimal("1000.0")
    assert by_last4["9579"] == Decimal("1800.0")
    assert sum(deposit.amount for deposit in statement.deposits) == Decimal("2800.0")


def test_parse_earnings_statement_text_excludes_zero_current_period_reimbursements() -> None:
    statement = parse_earnings_statement_text(REAL_PAYSTUB_TEXT)
    labels = {line.label for line in statement.reimbursement_lines}
    assert labels == {
        "QSEHRA",
        "Late-night meal reimbursement - 6/3/26",
        "Conference registration (Reimbursement #7)",
    }
    assert sum(line.amount for line in statement.reimbursement_lines) == Decimal("400.00")


def test_parse_earnings_statement_text_deposits_reconcile_against_net_pay_plus_reimbursements() -> None:
    statement = parse_earnings_statement_text(REAL_PAYSTUB_TEXT)
    total_deposited = sum(deposit.amount for deposit in statement.deposits)
    total_owed = statement.net_pay + sum(line.amount for line in statement.reimbursement_lines)
    # Exact, not approximate: both sides are parsed straight off the paystub
    # as `Decimal`, so a statement reconciles to the cent or it is wrong.
    assert total_deposited == total_owed
