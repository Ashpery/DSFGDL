import base64
import io
import unittest
import wave

from character_voices import synthesize_voice


class CharacterVoiceTests(unittest.TestCase):
    def test_designer_and_critic_generate_distinct_wav_clips(self):
        designer = synthesize_voice("designer", "Decorating the section")
        critic = synthesize_voice("critic", "This section needs revision")
        self.assertEqual(designer["mime"], "audio/wav")
        self.assertNotEqual(designer["audio_base64"], critic["audio_base64"])
        self.assertGreater(designer["duration_ms"], 0)

    def test_output_is_valid_mono_pcm_wav(self):
        result = synthesize_voice("designer", "Hello")
        raw = base64.b64decode(result["audio_base64"])
        with wave.open(io.BytesIO(raw), "rb") as wav:
            self.assertEqual(wav.getnchannels(), 1)
            self.assertEqual(wav.getsampwidth(), 2)
            self.assertEqual(wav.getframerate(), 22050)

    def test_volume_zero_is_silent(self):
        result = synthesize_voice("critic", "Checking", volume=0)
        raw = base64.b64decode(result["audio_base64"])
        with wave.open(io.BytesIO(raw), "rb") as wav:
            self.assertEqual(set(wav.readframes(wav.getnframes())), {0})

    def test_rejects_unknown_character(self):
        with self.assertRaises(ValueError):
            synthesize_voice("assistant", "Hello")

    def test_rejects_empty_or_oversized_text(self):
        with self.assertRaises(ValueError):
            synthesize_voice("designer", " ")
        with self.assertRaises(ValueError):
            synthesize_voice("designer", "x" * 1001)

    def test_rejects_invalid_volume(self):
        with self.assertRaises(ValueError):
            synthesize_voice("designer", "Hello", volume=1.1)


if __name__ == "__main__":
    unittest.main()
