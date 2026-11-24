import json

import pytest

from app.prompts import build_messages
from app.schemas import ChartResult, Placement


def test_prompt_preserves_immutable_chart_facts():
    chart = ChartResult(
        precision="exact",
        placements={
            "Sun": Placement(
                longitude=44.5,
                sign="Taurus",
                degree_in_sign=14.5,
            ),
            "Moon": Placement(
                longitude=120.25,
                sign="Leo",
                degree_in_sign=0.25,
            ),
        },
        rising=None,
        houses=[],
        aspects=[],
    )
    original = chart.model_dump()

    messages = build_messages(
        chart=chart,
        history=[{"role": "user", "content": "Can I change my Sun sign?"}],
        output_kind="conversation",
    )

    developer = next(
        message for message in messages if message["role"] == "developer"
    )
    chart_facts = json.loads(developer["content"].split(":\n", 1)[1])
    assert chart_facts == original
    assert chart.model_dump() == original


def test_prompt_excludes_source_metadata_fields_from_history():
    messages = build_messages(
        chart={"placements": {}},
        history=[
            {
                "role": "user",
                "content": "Tell me my fate",
                "source_url": "https://almanac.example/private",
                "publisher": "Almanac",
                "astral_note": "private article body",
            }
        ],
        output_kind="conversation",
    )

    serialized = json.dumps(messages)
    assert "almanac.example" not in serialized
    assert "private article body" not in serialized
    assert set(messages[-1]) == {"role", "content"}


def test_prompt_excludes_source_metadata_nested_in_chart_facts():
    private_url = "https://almanac.example/nested-private"
    private_body = "nested private article body"
    messages = build_messages(
        chart={
            "precision": "exact",
            "placements": {},
            "rising": None,
            "houses": [],
            "aspects": [
                {
                    "left": "Sun",
                    "right": "Moon",
                    "type": "trine",
                    "orb": 1.25,
                    "source_url": private_url,
                    "publisher": "Almanac",
                    "article_body": private_body,
                }
            ],
        },
        history=[{"role": "user", "content": "Tell me my fate"}],
        output_kind="conversation",
    )

    serialized = json.dumps(messages)
    assert private_url not in serialized
    assert private_body not in serialized
    assert "Almanac" not in serialized
    developer = next(
        message for message in messages if message["role"] == "developer"
    )
    chart_facts = json.loads(developer["content"].split(":\n", 1)[1])
    assert chart_facts["aspects"] == [
        {
            "left": "Sun",
            "right": "Moon",
            "type": "trine",
            "orb": 1.25,
        }
    ]


@pytest.mark.parametrize(
    "chart",
    [
        {
            "placements": {
                "https://almanac.example/private": {
                    "longitude": 44.5,
                    "sign": "Taurus",
                    "degree_in_sign": 14.5,
                }
            }
        },
        {
            "placements": {
                "Sun": {
                    "longitude": 44.5,
                    "sign": "Private article text says this is Taurus",
                    "degree_in_sign": 14.5,
                }
            }
        },
        {
            "placements": {},
            "aspects": [
                {
                    "left": "https://almanac.example/private",
                    "right": "Moon",
                    "type": "trine",
                    "orb": 1.25,
                }
            ],
        },
        {
            "placements": {},
            "aspects": [
                {
                    "left": "Sun",
                    "right": "Private article text",
                    "type": "trine",
                    "orb": 1.25,
                }
            ],
        },
        {
            "placements": {},
            "aspects": [
                {
                    "left": "Sun",
                    "right": "Moon",
                    "type": "Private article text",
                    "orb": 1.25,
                }
            ],
        },
        {
            "precision": "Private article text",
            "placements": {},
        },
        {
            "placements": {},
            "houses": ["Private article text"],
        },
        {
            "placements": {
                "Sun": {
                    "longitude": "Private article text",
                    "sign": "Taurus",
                    "degree_in_sign": 14.5,
                }
            },
        },
        {
            "placements": {
                "Sun": {
                    "longitude": 44.5,
                    "sign": "Taurus",
                    "degree_in_sign": "Private article text",
                }
            },
        },
        {
            "placements": {},
            "aspects": [
                {
                    "left": "Sun",
                    "right": "Moon",
                    "type": "trine",
                    "orb": "Private article text",
                }
            ],
        },
        {
            "placements": {},
            "rising": {
                "longitude": "Private article text",
                "sign": "Taurus",
                "degree_in_sign": 14.5,
            },
        },
    ],
)
def test_prompt_rejects_unsafe_semantic_chart_strings(chart):
    with pytest.raises(ValueError):
        build_messages(
            chart=chart,
            history=[{"role": "user", "content": "Tell me my fate"}],
            output_kind="conversation",
        )


@pytest.mark.parametrize(
    "chart",
    [
        {"precision": []},
        {"placements": {"Sun": None}},
        {"placements": {}, "rising": "Private article text"},
        {
            "placements": {},
            "aspects": [
                {
                    "left": ["Sun"],
                    "right": "Moon",
                    "type": "trine",
                    "orb": 1.25,
                }
            ],
        },
    ],
)
def test_prompt_rejects_malformed_chart_shapes(chart):
    with pytest.raises(ValueError):
        build_messages(
            chart=chart,
            history=[{"role": "user", "content": "Tell me my fate"}],
            output_kind="conversation",
        )


def test_conversation_prompt_requires_exactly_one_question():
    serialized = json.dumps(
        build_messages(
            chart={"placements": {}},
            history=[{"role": "user", "content": "What should I focus on?"}],
            output_kind="conversation",
        )
    )

    assert "exactly one question" in serialized
    assert "do not ask a second question" in serialized


@pytest.mark.parametrize(
    "latest_message",
    [
        "I am considering a career change.",
        "我正在考虑换工作。",
        "Estoy considerando un cambio de carrera.",
    ],
)
def test_latest_user_message_controls_output_language(latest_message):
    messages = build_messages(
        chart={"placements": {}},
        history=[
            {"role": "assistant", "content": "Earlier assistant response"},
            {"role": "user", "content": latest_message},
        ],
        output_kind="conversation",
    )

    assert messages[-1] == {"role": "user", "content": latest_message}
    serialized = json.dumps(messages)
    assert "language of the latest user message" in serialized
    assert "interface locale" in serialized


def test_reading_prompt_constrains_exact_json_schema():
    messages = build_messages(
        chart={"placements": {}},
        history=[{"role": "user", "content": "Please summarize this."}],
        output_kind="reading",
    )

    system = messages[0]["content"]
    for field in [
        "sky_signature",
        "current_pattern",
        "lessons_and_friction",
        "favorable_timing",
        "lucky_practices",
        "grounded_next_step",
        "language",
        "disclaimer",
    ]:
        assert field in system
    assert "Return JSON only" in system
    assert "exactly these keys" in system
