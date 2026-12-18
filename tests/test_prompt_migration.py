import json
import unittest
from unittest.mock import Mock, patch

from app import prompt_enhancer as enhancer


class PromptMigrationTests(unittest.TestCase):
    def capture(self, model, structured=False):
        reply = '[{"mode":"edit","instruction":"Warm lighting","label":"暖光"}]' if structured else 'A quiet lake.'
        response = Mock(status_code=200)
        response.json.return_value = {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':reply}]}}]}
        session = Mock()
        session.post.return_value = response
        with patch.object(enhancer.settings, 'prompt_enhance_model', model), \
             patch.object(enhancer, '_generate_content_url', return_value='https://example.invalid/model'), \
             patch.object(enhancer.omni_client, '_requests_session', return_value=session), \
             patch.object(enhancer.omni_client, '_get_access_token', return_value='test'):
            fn = enhancer._call_model_json_sync if structured else enhancer._call_model_sync
            result = fn('Be concise.', 'A lake at sunrise.')
        return json.loads(session.post.call_args.kwargs['data']), result

    def test_text_request_uses_supported_38_effort(self):
        payload, result = self.capture('gemini-3.8-flash')
        self.assertEqual(payload['generationConfig']['thinkingConfig'], {'thinkingLevel':'LOW'})
        self.assertEqual(result, 'A quiet lake.')

    def test_suggestion_request_uses_supported_38_effort_and_schema(self):
        payload, result = self.capture('gemini-3.8-flash', structured=True)
        self.assertEqual(payload['generationConfig']['thinkingConfig'], {'thinkingLevel':'LOW'})
        self.assertIn('responseSchema', payload['generationConfig'])
        self.assertEqual(result[0]['mode'], 'edit')

    def test_legacy_override_and_unknown_model_keep_distinct_contracts(self):
        legacy, _ = self.capture('gemini-2.5-flash')
        self.assertEqual(legacy['generationConfig']['thinkingConfig'], {'thinkingBudget':0})
        custom, _ = self.capture('custom-flash')
        self.assertNotIn('thinkingConfig', custom['generationConfig'])


if __name__ == '__main__':
    unittest.main()
