"""Tests for the template option definitions.

The other parts of the option definitions are tested through the platforms that
use them.
"""

from typing import Any

import probatio
import pytest

from homeassistant.components.template.options import (
    Rule,
    TemplateOption,
    TemplatePlatformOptions,
)
from homeassistant.const import Platform
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector


@pytest.mark.parametrize(
    ("option", "error"),
    [
        pytest.param(
            {"selector": selector.TextSelector()},
            "A validator is required for this selector",
            id="selector_without_validator",
        ),
        pytest.param(
            {
                "selector": selector.TemplateSelector(),
                "required": True,
                "inclusive": "group",
            },
            "A required option cannot be in an inclusive group",
            id="required_and_inclusive",
        ),
    ],
)
def test_invalid_option(option: dict[str, Any], error: str) -> None:
    """Test options that cannot be turned into a schema are rejected."""
    with pytest.raises(ValueError, match=error):
        TemplateOption(**option)


def test_flow_schema_required_section() -> None:
    """Test a section with a required option is required and expanded.

    The section keeps the position of its first option.
    """
    options = TemplatePlatformOptions(
        domain=Platform.SWITCH,
        options={
            "first": TemplateOption(selector=selector.TemplateSelector()),
            "required_in_section": TemplateOption(
                selector=selector.ActionSelector(), required=True, section="required"
            ),
            "middle": TemplateOption(selector=selector.TemplateSelector()),
            "optional_in_section": TemplateOption(
                selector=selector.TemplateSelector(), section="required"
            ),
        },
    )

    schema = options.flow_schema("config", {})

    assert [key.schema for key in schema] == ["first", "required", "middle"]
    required_section = schema[probatio.Required("required")]
    assert isinstance(required_section, section)
    assert not required_section.options["collapsed"]
    assert [key.schema for key in required_section.schema.schema] == [
        "required_in_section",
        "optional_in_section",
    ]


def test_flow_schema_deprecated_option_keeps_definition() -> None:
    """Test showing a deprecated option read only does not change its definition."""
    template_selector = selector.TemplateSelector()
    options = TemplatePlatformOptions(
        domain=Platform.SWITCH,
        options={
            "deprecated": TemplateOption(selector=template_selector, deprecated=True)
        },
    )

    schema = options.flow_schema("options", {"deprecated": "{{ 1 }}"})

    assert schema[probatio.Optional("deprecated")] == selector.TemplateSelector(
        {"read_only": True}
    )
    assert template_selector == selector.TemplateSelector()


def test_preview_errors_keep_first_error_of_field() -> None:
    """Test the preview shows the first broken rule of a field, like saving does."""
    options = TemplatePlatformOptions(
        domain=Platform.SWITCH,
        options={
            "first": TemplateOption(selector=selector.TemplateSelector()),
            "second": TemplateOption(selector=selector.TemplateSelector()),
        },
        rules=(
            Rule(
                validator=probatio.AtLeastOne("first"),
                error="first_required",
                field="first",
            ),
            Rule(
                validator=probatio.AtLeastOne("second"),
                error="second_required",
                field="first",
            ),
        ),
    )

    assert options.preview_errors({}, {}) == {
        "first": "at least one of ['first'] is required"
    }
