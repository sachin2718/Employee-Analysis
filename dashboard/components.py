"""Reusable Streamlit components and dashboard number formatting."""

from __future__ import annotations

import html
import math
from typing import Any

import streamlit as st


def format_number(
    value: Any,
    format_type: str = "number",
    *,
    currency_symbol: str = "$",
    decimals: int = 1,
) -> str:
    """Format a number as a grouped value, currency, compact K/M, or percent."""
    if value is None:
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    if not math.isfinite(number):
        return "—"

    if format_type == "currency":
        return f"{currency_symbol}{number:,.{decimals}f}"
    if format_type == "compact":
        absolute = abs(number)
        if absolute >= 1_000_000:
            return f"{number / 1_000_000:,.{decimals}f}M"
        if absolute >= 1_000:
            return f"{number / 1_000:,.{decimals}f}K"
        return f"{number:,.{decimals}f}"
    if format_type in {"percent", "percentage"}:
        return f"{number:,.{decimals}f}%"
    if format_type != "number":
        raise ValueError("format_type must be number, currency, compact, or percent")
    return f"{number:,.{decimals}f}"


def kpi_card(
    title: str,
    value: Any,
    delta: Any = None,
    icon: str | None = None,
    value_tone: str | None = None,
    delta_tone: str | None = None,
) -> None:
    """Render a styled KPI card with an optional icon and change indicator."""
    safe_title = html.escape(str(title))
    safe_value = html.escape(str(value))
    safe_icon = html.escape(str(icon)) if icon else ""
    allowed_tones = {None, "positive", "warning", "negative"}
    if value_tone not in allowed_tones or delta_tone not in allowed_tones:
        raise ValueError("value_tone and delta_tone must be positive, warning, negative, or None")
    tone_class = f" {value_tone}" if value_tone else ""
    delta_html = ""
    if delta is not None and str(delta).strip():
        delta_text = str(delta)
        is_negative = delta_text.strip().startswith(("-", "−")) or delta_text.strip().lower().startswith("↓")
        tone = delta_tone or ("negative" if is_negative else "positive")
        delta_html = f'<div class="ei-kpi-delta {tone}">{html.escape(delta_text)}</div>'
    icon_html = f'<span class="ei-kpi-icon">{safe_icon}</span>' if safe_icon else ""
    st.markdown(
        f'<div class="ei-kpi-card"><div class="ei-kpi-top">{icon_html}'
        f'<span class="ei-kpi-title">{safe_title}</span></div>'
        f'<div class="ei-kpi-value{tone_class}">{safe_value}</div>{delta_html}</div>',
        unsafe_allow_html=True,
    )


def section_header(title: str, subtitle: str) -> None:
    """Render a section title and supporting description."""
    st.markdown(
        f'<div class="ei-section-header"><div class="ei-section-mark"></div>'
        f'<div><h2>{html.escape(str(title))}</h2><p>{html.escape(str(subtitle))}</p></div></div>',
        unsafe_allow_html=True,
    )


def insight_box(text: str) -> None:
    """Render a short, highlighted analytical observation."""
    st.markdown(
        f'<div class="ei-insight"><span class="ei-insight-label">INSIGHT</span>'
        f'<span>{html.escape(str(text))}</span></div>',
        unsafe_allow_html=True,
    )


def format_currency(value: Any, currency_symbol: str = "$", decimals: int = 0) -> str:
    """Convenience wrapper for standard currency formatting."""
    return format_number(value, "currency", currency_symbol=currency_symbol, decimals=decimals)


def format_compact(value: Any, decimals: int = 1) -> str:
    """Convenience wrapper for K/M abbreviations."""
    return format_number(value, "compact", decimals=decimals)


def format_percentage(value: Any, decimals: int = 1) -> str:
    """Convenience wrapper for percentage values expressed from 0 to 100."""
    return format_number(value, "percent", decimals=decimals)
