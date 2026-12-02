import json
import os
import tempfile
import unittest

from src.processing.chunker import chunk_sentences, split_oversized_text
from src.processing.pipeline import process_documents, process_one_file
from src.processing.schema import validate_chunk_row, validate_jsonl_file
from src.processing.text_utils import Tokenizer


class ChunkerTests(unittest.TestCase):
    def test_respects_max_tokens(self):
        text = "Palavra. " * 2000
        chunks = chunk_sentences(text, max_tokens=100, overlap=0, min_chunk_chars=20)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(chunk["token_count"], 100)

    def test_split_oversized_text(self):
        tok = Tokenizer()
        text = "A" * 5000
        parts = split_oversized_text(text, max_tokens=50, tok=tok)
        self.assertGreater(len(parts), 1)
        for part in parts:
            self.assertLessEqual(tok.count(part), 50)


class SchemaTests(unittest.TestCase):
    def test_validate_chunk_row(self):
        row = {
            "doc_id": "doc-1",
            "chunk_id": "doc-1-00000",
            "text": "Conteúdo institucional da UFFS.",
            "metadata": {
                "filename": "regulamento.pdf",
                "ext": ".pdf",
                "sha256": "abc123",
                "type": "pdf",
                "size_bytes": 100,
                "chunk_index": 0,
                "token_count": 10,
            },
        }
        ok, message = validate_chunk_row(row)
        self.assertTrue(ok, message)


class PipelineTests(unittest.TestCase):
    def test_overwrite_on_reprocess_and_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_dir = os.path.join(tmp, "input")
            output_dir = os.path.join(tmp, "output")
            os.makedirs(input_dir)

            sample_path = os.path.join(input_dir, "regulamento.txt")
            with open(sample_path, "w", encoding="utf-8") as handle:
                handle.write(
                    "Como solicitar trancamento de matricula na UFFS. "
                    "Consulte o regulamento da graduacao para prazos e documentos."
                )

            index = process_documents(
                input_dir=input_dir,
                output_base=output_dir,
                max_tokens=80,
                overlap=10,
                min_chunk_chars=20,
            )
            self.assertIsNotNone(index)
            assert index is not None
            self.assertEqual(index["stats"]["total_documents"], 1)

            index_path = os.path.join(output_dir, "index.json")
            self.assertTrue(os.path.exists(index_path))

            jsonl_files = os.listdir(os.path.join(output_dir, "chunks"))
            self.assertEqual(len(jsonl_files), 1)

            with open(os.path.join(output_dir, "chunks", jsonl_files[0]), encoding="utf-8") as handle:
                first_run_lines = handle.readlines()

            process_documents(
                input_dir=input_dir,
                output_base=output_dir,
                max_tokens=80,
                overlap=10,
                min_chunk_chars=20,
            )

            with open(os.path.join(output_dir, "chunks", jsonl_files[0]), encoding="utf-8") as handle:
                second_run_lines = handle.readlines()

            self.assertEqual(len(first_run_lines), len(second_run_lines))

            chunks_path = os.path.join(output_dir, "chunks", jsonl_files[0])
            count, errors = validate_jsonl_file(chunks_path, max_tokens=80)
            self.assertEqual(errors, [])
            self.assertGreater(count, 0)

            with open(chunks_path, encoding="utf-8") as handle:
                row = json.loads(handle.readline())
            self.assertEqual(row["metadata"]["source_path"], "regulamento.txt")
            self.assertNotIn("/home/", row["metadata"]["path"])


if __name__ == "__main__":
    unittest.main()
