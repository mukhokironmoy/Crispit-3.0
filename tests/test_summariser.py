import pytest

from engine.summariser import summarise_youtube_url


class FakeTranscript:
    video_id = "123"
    video_url = "url"
    video_title = "title"
    channel_name = "channel"
    transcript_text = "some text"
    word_count = 100


class FakePrompt:
    mode_key = "text_crisp"
    output_type = "text"
    prompt_template_version = 1
    final_prompt = "prompt"


class FakeResponse:
    def __init__(self, content):
        self.content = content


class FakeLlm:
    def invoke(self, messages):
        return FakeResponse("""
        {
            "channel_name": "Test",
            "video_title": "Video",
            "mode": "text_crisp",
            "points": ["a","b","c"]
        }
        """)


def test_primary_provider_success(monkeypatch):

    # Patch all boundaries
    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: FakePrompt()
    )

    monkeypatch.setattr(
        "engine.summariser._build_llm",
        lambda config: FakeLlm()
    )

    result = summarise_youtube_url(
        url="dummy",
        mode_key="text_crisp",
        provider="gemini",
        api_key="fake",
    )

    assert result.provider_used == "gemini"
    assert result.fallback_attempted is False
    assert result.pdf_path is None

def test_validation_retry_then_success(monkeypatch):

    outputs = [
        "invalid json",
        """
        {
            "channel_name": "Test",
            "video_title": "Video",
            "mode": "text_crisp",
            "points": ["a","b","c"]
        }
        """
    ]

    class RetryFakeLlm:
        def __init__(self):
            self.calls = []

        def invoke(self, messages):
            self.calls.append(messages[0].content)
            return FakeResponse(outputs.pop(0))

    fake_llm = RetryFakeLlm()

    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: FakePrompt()
    )

    monkeypatch.setattr(
        "engine.summariser._build_llm",
        lambda config: fake_llm
    )

    result = summarise_youtube_url(
        url="dummy",
        mode_key="text_crisp",
        provider="gemini",
        api_key="fake",
    )

    assert len(fake_llm.calls) == 2
    assert "PREVIOUS ATTEMPT FAILED" in fake_llm.calls[1]


def test_validation_retry_exhausted(monkeypatch):

    class AlwaysBadLlm:
        def invoke(self, messages):
            return FakeResponse("invalid json")

    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: FakePrompt()
    )

    monkeypatch.setattr(
        "engine.summariser._build_llm",
        lambda config: AlwaysBadLlm()
    )

    from engine.output_validator import ValidatorRetryExhausted

    with pytest.raises(ValidatorRetryExhausted):
        summarise_youtube_url(
            url="dummy",
            mode_key="text_crisp",
            provider="gemini",
            api_key="fake",
        )

def test_rate_limit_fallback(monkeypatch):

    class RateLimitExc(Exception):
        pass

    class FirstLlm:
        def invoke(self, messages):
            raise Exception("rate limit exceeded")

    class SecondLlm:
        def invoke(self, messages):
            return FakeResponse("""
            {
                "channel_name": "Test",
                "video_title": "Video",
                "mode": "text_crisp",
                "points": ["a","b","c"]
            }
            """)

    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: FakePrompt()
    )

    calls = []

    def fake_build_llm(config):
        calls.append(config.provider)
        return FirstLlm() if len(calls) == 1 else SecondLlm()

    monkeypatch.setattr(
        "engine.summariser._build_llm",
        fake_build_llm
    )

    from engine.summariser import LlmProviderConfig

    result = summarise_youtube_url(
        url="dummy",
        mode_key="text_crisp",
        provider="gemini",
        api_key="fake",
        fallback_providers=[
            LlmProviderConfig(provider="groq", api_key="fake")
        ],
    )

    assert result.provider_used == "groq"
    assert result.fallback_attempted is True


def test_invalid_key_no_fallback(monkeypatch):

    class BadLlm:
        def invoke(self, messages):
            raise Exception("invalid api key")

    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: FakePrompt()
    )

    monkeypatch.setattr(
        "engine.summariser._build_llm",
        lambda config: BadLlm()
    )

    with pytest.raises(Exception):
        summarise_youtube_url(
            url="dummy",
            mode_key="text_crisp",
            provider="gemini",
            api_key="bad",
        )

def test_pdf_render_success(monkeypatch, tmp_path):

    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    class PdfPrompt:
        mode_key = "pdf_crisp"
        output_type = "pdf"
        prompt_template_version = 1
        final_prompt = "prompt"

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: PdfPrompt()
    )

    class PdfFakeLlm:
        def invoke(self, messages):
            return FakeResponse("""
            {
                "channel_name": "Test",
                "video_title": "Video",
                "video_url": "url",
                "mode": "pdf_crisp",
                "points": ["a","b","c","d","e"]
            }
            """)

    # ✅ THIS LINE WAS MISSING
    monkeypatch.setattr(
        "engine.summariser._build_llm",
        lambda config: PdfFakeLlm()
    )

    monkeypatch.setattr(
        "engine.summariser.render_summary_pdf",
        lambda output: str(tmp_path / "test.pdf")
    )

    result = summarise_youtube_url(
        url="dummy",
        mode_key="pdf_crisp",
        provider="gemini",
        api_key="fake",
    )

    assert result.pdf_path is not None


def test_pdf_render_failure(monkeypatch):

    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    class PdfPrompt:
        mode_key = "pdf_crisp"
        output_type = "pdf"
        prompt_template_version = 1
        final_prompt = "prompt"

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: PdfPrompt()
    )

    monkeypatch.setattr(
        "engine.summariser._build_llm",
        lambda config: FakeLlm()
    )

    monkeypatch.setattr(
        "engine.summariser.render_summary_pdf",
        lambda output: (_ for _ in ()).throw(Exception("PDF failed"))
    )

    with pytest.raises(Exception):
        summarise_youtube_url(
            url="dummy",
            mode_key="pdf_crisp",
            provider="gemini",
            api_key="fake",
        )


def test_save_to_supabase_requires_real_ids(monkeypatch):

    monkeypatch.setattr(
        "engine.summariser._fetch_transcript_and_metadata",
        lambda url: FakeTranscript()
    )

    monkeypatch.setattr(
        "engine.summariser._build_prompt",
        lambda mode, transcript, custom: FakePrompt()
    )

    monkeypatch.setattr(
        "engine.summariser._build_llm",
        lambda config: FakeLlm()
    )

    with pytest.raises(ValueError, match="job_id, user_id, and video_db_id"):
        summarise_youtube_url(
            url="dummy",
            mode_key="text_crisp",
            provider="gemini",
            api_key="fake",
            save_to_supabase=True,
        )
