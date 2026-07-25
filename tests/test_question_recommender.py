import unittest

from src.question_recommender import recommend_questions


class QuestionRecommenderTest(unittest.TestCase):
    def test_recommends_document_specific_questions_from_chunks(self):
        chunks = [
            {
                "content": "AI 对劳动市场软硬技能的影响包括技能需求结构变化、岗位替代风险和人机协作能力提升。",
                "chunk_index": 1,
            },
            {
                "content": "研究发现，生成式 AI 会提高对数据分析、问题拆解和跨部门沟通能力的要求。",
                "chunk_index": 2,
            },
            {
                "content": "结论指出，学生需要同时培养技术理解和产品判断，才能适应新的就业环境。",
                "chunk_index": 3,
            },
        ]

        questions = recommend_questions(chunks, document_name="AI对劳动市场软硬技能的影响.pdf", limit=3)

        self.assertEqual(len(questions), 3)
        joined = "\n".join(questions)
        self.assertIn("劳动市场", joined)
        self.assertIn("技能", joined)
        self.assertTrue(all(question.endswith("？") for question in questions))
        self.assertNotIn("GPT 和 Transformer", joined)

    def test_falls_back_to_generic_questions_without_chunks(self):
        questions = recommend_questions([], document_name="", limit=3)

        self.assertEqual(len(questions), 3)
        self.assertIn("这份资料主要讲了什么？", questions)


if __name__ == "__main__":
    unittest.main()
