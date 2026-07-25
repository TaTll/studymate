import unittest
from unittest.mock import patch

from src import learning_agent
from src.learning_skills import build_formula_markdown


class LearningAgentTest(unittest.TestCase):
    def test_build_learning_plan_uses_goal_specific_steps(self):
        doc = {"id": 1, "file_name": "rag_notes.md", "file_type": "Markdown", "chunk_count": 3}

        plan = learning_agent.build_learning_plan(doc, "考试复习")

        self.assertEqual(plan.document_id, 1)
        self.assertEqual(plan.goal, "考试复习")
        self.assertEqual(len(plan.steps), 6)
        self.assertEqual(plan.steps[0].name, "资料识别")
        self.assertEqual(plan.steps[1].name, "考点提取")
        self.assertEqual(plan.steps[2].name, "题型拆分")
        self.assertEqual(plan.steps[3].name, "自测生成")
        self.assertEqual(plan.steps[4].name, "复习优先级")

    def test_paper_reading_plan_uses_paper_specific_steps(self):
        doc = {"id": 2, "file_name": "paper.md", "file_type": "PDF", "chunk_count": 8}

        plan = learning_agent.build_learning_plan(doc, "论文精读")

        step_names = [step.name for step in plan.steps]
        self.assertEqual(step_names[0], "论文识别")
        self.assertIn("研究问题", step_names)
        self.assertIn("方法拆解", step_names)
        self.assertIn("证据核对", step_names)
        self.assertIn("局限与追问", step_names)

    def test_extract_key_points_prefers_substantive_chunks(self):
        doc = {"id": 1, "file_name": "rag_notes.md"}
        chunks = [
            {
                "id": 11,
                "content": "RAG 会先检索资料片段，再让大模型基于证据生成回答，从而降低幻觉。",
                "chunk_index": 1,
            },
            {
                "id": 12,
                "content": "知识卡片把长文档拆成概念、解释、例子和复习问题，适合复习。",
                "chunk_index": 2,
            },
        ]

        points = learning_agent.extract_key_points(doc, chunks, "快速理解", limit=2)

        self.assertEqual(len(points), 2)
        self.assertEqual(points[0].source_chunk, 11)
        self.assertIn("RAG", points[0].title)
        self.assertIn("降低幻觉", points[0].explanation)
        self.assertTrue(points[0].review_question.endswith("？"))

    def test_quick_understanding_report_builds_summary_concepts_and_questions(self):
        doc = {"id": 3, "file_name": "rag_notes.md", "file_type": "Markdown", "chunk_count": 3}
        chunks = [
            {
                "id": 31,
                "content": "Retrieval-Augmented Generation, also known as RAG, first retrieves relevant passages from a knowledge base before generating an answer.",
                "chunk_index": 1,
            },
            {
                "id": 32,
                "content": "For students, RAG helps connect uploaded course notes with AI explanations and source citations.",
                "chunk_index": 2,
            },
            {
                "id": 33,
                "content": "Knowledge cards turn long documents into small review units with a concept, short explanation, example, and review question.",
                "chunk_index": 3,
            },
        ]

        workspace = learning_agent.build_workspace_from_parts(doc, chunks, "快速理解", limit=5)

        self.assertIsNotNone(workspace.reading_report)
        self.assertEqual(workspace.reading_report["title"], "快速理解报告")
        self.assertEqual(workspace.reading_report["basic_info"]["document_name"], "rag_notes.md")
        self.assertEqual(len(workspace.reading_report["three_sentence_summary"]), 3)
        self.assertTrue(workspace.reading_report["core_concepts"])
        self.assertIn("先读整体摘要", workspace.reading_report["reading_order"][0])
        self.assertTrue(workspace.reading_report["follow_up_questions"])
        self.assertIn("RAG", [point.title for point in workspace.key_points])

    def test_quick_understanding_summary_skips_markdown_noise(self):
        doc = {"id": 5, "file_name": "api_notes.md", "file_type": "Markdown", "chunk_count": 1}
        chunks = [
            {
                "id": 51,
                "content": "大模型技术底座理解\n\n1.1 OpenAI API 深入理解 Chat Completions API 一、是什么？\n\n概念 / 说明\nAgent / 执行-生成图表\n\nOpenAI API 是目前主流的大模型调用接口。",
                "chunk_index": 1,
            }
        ]

        workspace = learning_agent.build_workspace_from_parts(doc, chunks, "快速理解", limit=5)
        summary = "\n".join(workspace.reading_report["three_sentence_summary"])
        concepts = " / ".join(workspace.reading_report["core_concepts"])

        self.assertNotIn("###", summary)
        self.assertNotIn("|", concepts)
        self.assertNotIn("概念 / 说明", summary)
        self.assertIn("OpenAI API", summary)

    def test_exam_review_report_builds_exam_points_and_quiz(self):
        doc = {"id": 4, "file_name": "final_review.md", "file_type": "Markdown", "chunk_count": 4}
        chunks = [
            {
                "id": 41,
                "content": "重点：RAG 的定义是检索增强生成，考试常考它为什么能减少大模型幻觉。",
                "chunk_index": 1,
            },
            {
                "id": 42,
                "content": "易错点：Embedding 不是数据库本身，而是把文本转成向量表示，用于相似度检索。",
                "chunk_index": 2,
            },
            {
                "id": 43,
                "content": "对比题：关键词检索依赖字面匹配，向量检索更适合同义表达和语义相似问题。",
                "chunk_index": 3,
            },
            {
                "id": 44,
                "content": "应用题：如果用户上传课程笔记后提问，系统应先检索相关片段，再生成带引用的回答。",
                "chunk_index": 4,
            },
        ]

        workspace = learning_agent.build_workspace_from_parts(doc, chunks, "考试复习", limit=6)

        self.assertIsNotNone(workspace.reading_report)
        self.assertEqual(workspace.reading_report["title"], "期末复习报告")
        self.assertIn("RAG", workspace.reading_report["exam_points"][0])
        self.assertTrue(workspace.reading_report["pitfalls"])
        self.assertTrue(workspace.reading_report["quiz_questions"])
        self.assertIn("优先复习", workspace.reading_report["review_priority"][0])
        self.assertIn("RAG", [point.title for point in workspace.key_points])

    def test_paper_reading_extracts_research_method_evidence_and_limitation(self):
        doc = {"id": 2, "file_name": "paper.md"}
        chunks = [
            {
                "id": 21,
                "content": "Abstract: This paper studies how retrieval augmented generation reduces hallucination in learning assistants. The research question is whether citation-grounded answers improve student trust.",
                "chunk_index": 1,
            },
            {
                "id": 22,
                "content": "Method: We propose a pipeline that first retrieves relevant passages, then asks the model to answer only with evidence from those passages.",
                "chunk_index": 2,
            },
            {
                "id": 23,
                "content": "Experiments show that citation-grounded answers improve perceived reliability compared with a baseline chatbot.",
                "chunk_index": 3,
            },
            {
                "id": 24,
                "content": "Limitations: The evaluation uses a small course dataset and does not test long-term learning outcomes.",
                "chunk_index": 4,
            },
        ]

        points = learning_agent.extract_key_points(doc, chunks, "论文精读", limit=6)
        titles = [point.title for point in points]

        self.assertIn("研究问题", titles)
        self.assertIn("方法思路", titles)
        self.assertIn("证据与实验", titles)
        self.assertIn("局限与追问", titles)
        research_point = next(point for point in points if point.title == "研究问题")
        self.assertEqual(research_point.source_chunk, 21)
        self.assertIn("student trust", research_point.explanation)

    def test_paper_reading_report_groups_deep_reading_sections(self):
        doc = {"id": 2, "file_name": "paper.md"}
        chunks = [
            {
                "id": 21,
                "content": "Abstract: This paper studies how retrieval augmented generation reduces hallucination in learning assistants. The research question is whether citation-grounded answers improve student trust.",
                "chunk_index": 1,
            },
            {
                "id": 22,
                "content": "Method: We propose a pipeline that first retrieves relevant passages, then asks the model to answer only with evidence from those passages.",
                "chunk_index": 2,
            },
            {
                "id": 23,
                "content": "Experiments show that citation-grounded answers improve perceived reliability compared with a baseline chatbot.",
                "chunk_index": 3,
            },
            {
                "id": 24,
                "content": "Limitations: The evaluation uses a small course dataset and does not test long-term learning outcomes.",
                "chunk_index": 4,
            },
            {
                "id": 25,
                "content": "The objective is L = L_answer + lambda * L_citation, where L_answer optimizes answer quality and L_citation encourages citation grounding.",
                "chunk_index": 5,
            },
        ]

        workspace = learning_agent.build_workspace_from_parts(doc, chunks, "论文精读", limit=6)

        self.assertIsNotNone(workspace.reading_report)
        self.assertEqual(workspace.reading_report["title"], "论文精读报告")
        self.assertEqual(workspace.reading_report["basic_info"]["document_name"], "paper.md")
        self.assertIn("citation-grounded answers", workspace.reading_report["one_sentence_summary"])
        sections = workspace.reading_report["sections"]
        self.assertIn("研究问题", sections)
        self.assertIn("方法思路", sections)
        self.assertIn("证据与实验", sections)
        self.assertIn("核心贡献", sections)
        self.assertIn("局限与追问", sections)
        self.assertIn("long-term learning outcomes", sections["局限与追问"])
        formula_markdown = workspace.reading_report["formula_markdown"]
        self.assertIn("## 关键公式整理", formula_markdown)
        self.assertIn("$$", formula_markdown)
        self.assertIn("L = L_{answer} + \\lambda \\cdot L_{citation}", formula_markdown)
        self.assertIn("L_{answer}", formula_markdown)
        self.assertIn("answer quality", formula_markdown)
        self.assertIn("L_{citation}", formula_markdown)
        self.assertIn("citation grounding", formula_markdown)
        self.assertIn("我是否知道论文解决什么问题？", workspace.reading_report["self_checklist"])

    def test_formula_markdown_keeps_function_style_formula_intact(self):
        chunks = [
            {
                "content": "The Probit model is Prob(Bigdata_dummy = 1 | Xijpt, t-1, Indj, Yeart) = Phi(beta0 + beta1 Xijpt,t-1 + Indj + Yeart). Bigdata_dummy indicates whether the annual report mentions big data.",
            }
        ]

        markdown = build_formula_markdown(chunks)
        rendered_formula = markdown.split("$$")[1].strip()

        self.assertIn("Prob(Bigdata_{dummy} = 1 \\mid Xijpt, t-1, Indj, Yeart) = \\Phi", rendered_formula)
        self.assertNotEqual("dummy = 1 | Xijpt", rendered_formula)

    def test_formula_markdown_explains_econometric_symbols(self):
        chunks = [
            {
                "content": "Probit model: Prob(Bigdata_dummy = 1 | Xijpt, t-1, Indj, Yeart) = Phi(beta0 + beta1 Xijpt,t-1 + Indj + Yeart). Bigdata_dummy is a dummy variable equal to 1 when the annual report mentions big data, otherwise 0. Xijpt,t-1 are lagged firm characteristic controls. Indj and Yeart are industry and year fixed effects. lnBigdataijpt is the logarithm of big data keyword frequency plus one.",
            }
        ]

        markdown = build_formula_markdown(chunks)
        symbol_section = markdown.split("**原文依据**")[0]

        self.assertNotIn("- `$Prob`", symbol_section)
        self.assertNotIn("- `$\\Phi`", symbol_section)
        self.assertIn("虚拟变量", symbol_section)
        self.assertIn("滞后一期", symbol_section)
        self.assertIn("行业固定效应", symbol_section)
        self.assertIn("年份固定效应", symbol_section)

    @patch("src.learning_agent.add_card")
    def test_save_key_points_as_cards_reuses_existing_card_store(self, add_card):
        add_card.side_effect = [101, 102]
        points = [
            learning_agent.KeyPoint(
                title="RAG",
                explanation="RAG 先检索证据再生成回答。",
                example="用户提问论文观点时，系统先找相关段落。",
                review_question="RAG 如何降低幻觉？",
                source_chunk=11,
            ),
            learning_agent.KeyPoint(
                title="知识卡片",
                explanation="知识卡片把长文档拆成复习单元。",
                example="把论文术语整理成概念卡。",
                review_question="知识卡片包含哪些字段？",
                source_chunk=12,
            ),
        ]

        card_ids = learning_agent.save_key_points_as_cards("rag_notes.md", points)

        self.assertEqual(card_ids, [101, 102])
        self.assertEqual(add_card.call_count, 2)
        first_call = add_card.call_args_list[0].kwargs
        self.assertEqual(first_call["source_document"], "rag_notes.md")
        self.assertEqual(first_call["generation_method"], "ai_agent")
        self.assertEqual(first_call["tags"], "学习 Agent")


if __name__ == "__main__":
    unittest.main()
