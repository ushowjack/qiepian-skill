from pathlib import Path
import subprocess
import sys
import unittest

from scripts.slice_arranger import (
    detect_semantic_fragments,
    detect_fillers,
    load_extra_fillers,
    load_plan,
    parse_transcript,
    render_output,
    validate_output,
)


FIXTURES = Path(__file__).parent / "fixtures"


class SliceArrangerTests(unittest.TestCase):
    def test_parse_transcript_assigns_stable_ids_and_preserves_text(self):
        text = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")

        records = parse_transcript(text)

        self.assertEqual([record.line_id for record in records], ["L000001", "L000002", "L000003"])
        self.assertEqual(records[0].timestamp, "00:14.580 - 00:26.900")
        self.assertEqual(records[0].text, "嗯我觉得这个地方其实特别关键")
        self.assertEqual(records[2].text, "这个不是技巧问题是判断力问题对吧")

    def test_detect_fillers_uses_longest_first_candidates(self):
        text = "嗯嗯就是说然后这个问题对吧"
        candidates = detect_fillers(text)

        self.assertEqual(
            [(candidate.start, candidate.end, candidate.text, candidate.kind) for candidate in candidates],
            [
                (0, 2, "嗯嗯", "hard_filler"),
                (2, 5, "就是说", "hard_filler"),
                (5, 7, "然后", "soft_filler"),
                (7, 9, "这个", "soft_filler"),
                (11, 13, "对吧", "hard_filler"),
            ],
        )

    def test_detect_fillers_includes_custom_filler_terms(self):
        text = "说实话这个判断很关键"
        candidates = detect_fillers(text, ("说实话",))

        self.assertEqual(candidates[0].text, "说实话")
        self.assertEqual(candidates[0].kind, "custom_filler")

    def test_detect_semantic_fragments_splits_condition_and_conclusion(self):
        text = "宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。"

        fragments = detect_semantic_fragments(text)

        self.assertEqual(
            [(fragment.fragment_id, fragment.start, fragment.end, fragment.text, fragment.kind) for fragment in fragments],
            [
                ("F001", 0, 10, "宏观上指标开始变红，", "condition"),
                ("F002", 10, 28, "这个时候行情真的是要非常非常警惕了。", "risk"),
            ],
        )

    def test_detect_fillers_does_not_treat_e_as_part_of_words(self):
        text = "社会消费品零售总额同比增长，金额不低，额，这句有口癖"

        candidates = detect_fillers(text)

        self.assertEqual([(candidate.text, candidate.kind) for candidate in candidates], [("额", "hard_filler")])

    def test_load_extra_fillers_reads_plain_text_and_markdown_bullets(self):
        custom_path = FIXTURES / "custom-fillers-example.md"
        custom_path.write_text("# comment\n- 说实话\n坦白讲\n", encoding="utf-8")
        self.addCleanup(custom_path.unlink)

        self.assertEqual(load_extra_fillers([custom_path]), ("说实话",))

    def test_parse_transcript_rejects_unparseable_lines(self):
        with self.assertRaisesRegex(ValueError, "invalid timestamp line"):
            parse_transcript("这不是时间戳行")

    def test_render_output_requires_takeaway_and_selection_reason(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        plan = {
            "clips": [
                {
                    "title": "判断力才是差距",
                    "items": [{"line_id": "L000003", "mask_ranges": [[0, 2]]}],
                }
            ]
        }

        with self.assertRaisesRegex(ValueError, "takeaway"):
            render_output(source, plan)

    def test_render_output_reorders_lines_and_masks_by_ranges(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        plan = load_plan((FIXTURES / "live-slice-basic-plan.json").read_text(encoding="utf-8"))
        expected = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")

        output = render_output(source, plan)

        self.assertEqual(output, expected)

    def test_render_output_allows_repeated_line_with_different_keep_ranges(self):
        source = "46:41.025 - 46:43.905 宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。\n"
        body = "宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。"
        condition_end = body.index("这")
        plan = {
            "clips": [
                {
                    "title": "指标变红要警惕",
                    "takeaway": "宏观指标变红时行情要警惕",
                    "selection_reason": "同一行里有条件和结论两个语义片段",
                    "items": [
                        {"line_id": "L000001", "role": "hook", "keep_ranges": [[condition_end, len(body)]]},
                        {"line_id": "L000001", "role": "support", "keep_ranges": [[0, condition_end]]},
                    ],
                }
            ]
        }

        output = render_output(source, plan)

        self.assertEqual(
            output,
            "#指标变红要警惕\n"
            "46:41.025 - 46:43.905 ----------这个时候行情真的是要非常非常警惕了。\n"
            "46:41.025 - 46:43.905 宏观上指标开始变红，------------------\n",
        )

    def test_render_output_rejects_duplicate_same_line_fragment(self):
        source = "46:41.025 - 46:43.905 宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。\n"
        plan = {
            "clips": [
                {
                    "title": "指标变红要警惕",
                    "takeaway": "宏观指标变红时行情要警惕",
                    "selection_reason": "重复同一个片段应该被拒绝",
                    "items": [
                        {"line_id": "L000001", "role": "hook", "keep_ranges": [[0, 11]]},
                        {"line_id": "L000001", "role": "support", "keep_ranges": [[0, 11]]},
                    ],
                }
            ]
        }

        with self.assertRaisesRegex(ValueError, "duplicate line fragment"):
            render_output(source, plan)

    def test_render_output_keeps_semantic_fragments_by_id(self):
        source = "46:41.025 - 46:43.905 宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。\n"
        plan = {
            "clips": [
                {
                    "title": "行情要警惕",
                    "takeaway": "指标变红后行情要警惕",
                    "selection_reason": "使用 parse 暴露的语义片段 ID 保留结论",
                    "items": [{"line_id": "L000001", "role": "hook", "keep_fragments": ["F002"]}],
                }
            ]
        }

        output = render_output(source, plan)

        self.assertEqual(
            output,
            "#行情要警惕\n"
            "46:41.025 - 46:43.905 ----------这个时候行情真的是要非常非常警惕了。\n",
        )

    def test_validate_output_accepts_rendered_output(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")

        validate_output(source, output)

    def test_validate_output_allows_repeated_timestamp_with_different_fragments(self):
        source = "46:41.025 - 46:43.905 宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。\n"
        output = (
            "#指标变红要警惕\n"
            "46:41.025 - 46:43.905 ----------这个时候行情真的是要非常非常警惕了。\n"
            "46:41.025 - 46:43.905 宏观上指标开始变红，------------------\n"
        )

        validate_output(source, output)

    def test_validate_output_rejects_repeated_timestamp_same_fragment(self):
        source = "46:41.025 - 46:43.905 宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。\n"
        output = (
            "#指标变红要警惕\n"
            "46:41.025 - 46:43.905 宏观上指标开始变红，------------------\n"
            "46:41.025 - 46:43.905 宏观上指标开始变红，------------------\n"
        )

        with self.assertRaisesRegex(ValueError, "duplicate timestamp fragment"):
            validate_output(source, output)

    def test_validate_output_allows_context_across_adjacent_lines(self):
        source = (
            "00:01.000 - 00:03.000 如果宏观指标开始变红，\n"
            "00:03.000 - 00:05.000 这个时候行情真的是要非常非常警惕了。\n"
        )
        output = (
            "#指标变红要警惕\n"
            "00:01.000 - 00:03.000 如果宏观指标开始变红，\n"
            "00:03.000 - 00:05.000 这个时候行情真的是要非常非常警惕了。\n"
        )

        validate_output(source, output)

    def test_validate_output_rejects_low_coherence_fragment(self):
        source = "00:03.000 - 00:05.000 这个时候行情真的是要非常非常警惕了。\n"
        output = "#指标变红要警惕\n00:03.000 - 00:05.000 这个时候行情真的是要非常非常警惕了。\n"

        with self.assertRaisesRegex(ValueError, "low coherence score"):
            validate_output(source, output)

    def test_validate_output_rejects_unicode_dash_in_body(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")
        bad_output = output.replace("--不是", "—-不是", 1)

        with self.assertRaisesRegex(ValueError, "changed source character"):
            validate_output(source, bad_output)

    def test_validate_output_rejects_rewritten_body_character(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")
        bad_output = output.replace("是判断力问题", "是判斷力问题", 1)

        with self.assertRaisesRegex(ValueError, "changed source character"):
            validate_output(source, bad_output)

    def test_validate_output_rejects_changed_body_length(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")
        bad_output = output.replace("特别关键", "特别关键啊", 1)

        with self.assertRaisesRegex(ValueError, "body length"):
            validate_output(source, bad_output)

    def test_validate_output_rejects_generic_topic_heading(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")
        bad_output = output.replace("#判断力才是差距", "#主题1", 1)

        with self.assertRaisesRegex(ValueError, "generic topic heading"):
            validate_output(source, bad_output)

    def test_validate_output_rejects_unmasked_custom_filler(self):
        source = "00:01.000 - 00:03.000 说实话这个判断很关键\n"
        output = "#判断很关键\n00:01.000 - 00:03.000 说实话这个判断很关键\n"

        with self.assertRaisesRegex(ValueError, "custom_filler"):
            validate_output(source, output, extra_fillers=("说实话",))

    def test_validate_output_allows_unmasked_e_inside_words(self):
        source = "00:01.000 - 00:03.000 整个社零的总额，同比是负增长0.6%。\n"
        output = "#社零转负\n00:01.000 - 00:03.000 整个社零的总额，同比是负增长0.6%。\n"

        validate_output(source, output)

    def test_validate_output_rejects_too_many_lines_in_single_clip(self):
        source = "".join(
            f"00:{second:02d}.000 - 00:{second:02d}.500 这是第{second}条有效观点\n" for second in range(1, 10)
        )
        output = "#单条切片过长\n" + source

        with self.assertRaisesRegex(ValueError, "too many lines in clip"):
            validate_output(source, output)

    def test_validate_output_rejects_repeated_sentence_level_body(self):
        source = (
            "00:01.000 - 00:03.000 这个判断真的非常关键\n"
            "00:04.000 - 00:06.000 这个判断真的非常关键\n"
        )
        output = (
            "#判断很关键\n"
            "00:01.000 - 00:03.000 这个判断真的非常关键\n"
            "\n"
            "#判断依然关键\n"
            "00:04.000 - 00:06.000 这个判断真的非常关键\n"
        )

        with self.assertRaisesRegex(ValueError, "repeated sentence-level body"):
            validate_output(source, output)


class SliceArrangerCliTests(unittest.TestCase):
    def test_cli_render_matches_expected_fixture(self):
        input_path = FIXTURES / "live-slice-basic-input.txt"
        plan_path = FIXTURES / "live-slice-basic-plan.json"
        expected = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")

        completed = subprocess.run(
            [sys.executable, "scripts/slice_arranger.py", "render", str(input_path), str(plan_path)],
            check=True,
            text=True,
            capture_output=True,
        )

        self.assertEqual(completed.stdout, expected)

    def test_cli_parse_outputs_semantic_fragments(self):
        input_path = FIXTURES / "live-slice-basic-input.txt"

        completed = subprocess.run(
            [sys.executable, "scripts/slice_arranger.py", "parse", str(input_path)],
            check=True,
            text=True,
            capture_output=True,
        )

        self.assertIn('"semantic_fragments"', completed.stdout)

    def test_cli_validate_accepts_expected_fixture(self):
        input_path = FIXTURES / "live-slice-basic-input.txt"
        output_path = FIXTURES / "live-slice-basic-expected.txt"

        completed = subprocess.run(
            [sys.executable, "scripts/slice_arranger.py", "validate", str(input_path), str(output_path)],
            check=True,
            text=True,
            capture_output=True,
        )

        self.assertEqual(completed.stdout, "ok\n")


class SkillBundleSyncTests(unittest.TestCase):
    def test_repo_local_skill_resources_are_synced(self):
        synced_paths = [
            "scripts/slice_arranger.py",
            "references/input-template.md",
            "references/plan-schema.md",
            "references/output-contract.md",
            "references/style-guide.md",
            "references/filler-dictionary.md",
            "references/sample-training.md",
            "assets/sample-transcript.md",
            "assets/good-examples.md",
            "assets/bad-examples.md",
            "assets/custom-fillers.txt",
        ]

        for relative_path in synced_paths:
            with self.subTest(relative_path=relative_path):
                source = Path(relative_path)
                bundled = Path(".agents/skills/live-slice-arranger") / relative_path
                self.assertEqual(
                    bundled.read_bytes(),
                    source.read_bytes(),
                    f"{bundled} is out of sync with {source}",
                )
