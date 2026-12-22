"""Validate the optimized retrieval aggregation and conversational refinements."""
import json
import unittest
from pathlib import Path
from time import perf_counter
from statistics import median
from copy import deepcopy

import numpy as np
from app.job_retriever import JobRetriever
from app.internship_integrity import is_quarantined
from app.conversation_intent import detect_intents, resolve_references
from app.conversation_context import ConversationStore
from app.conversation_schema import InternshipReference

ROOT = Path(__file__).resolve().parents[1]


def baseline_rank(retriever, scores, k):
    """Original M3 retrieval aggregation, using an identical score array."""
    results = {}
    for index in np.argsort(-scores):
        chunk = retriever.chunks[index]
        jid = chunk["job_id"]
        if jid in retriever.quarantined_job_ids:
            continue
        score = float(scores[index])
        if jid not in results:
            job = retriever.jobs[jid]
            results[jid] = {
                "job_id": jid, "job_title": job["job_title"], "company": job["company"],
                "location": job["location"], "domain": job["domain"], "work_mode": job["work_mode"],
                "semantic_score": score, "best_matching_section": chunk["section"], "matched_chunks": [], "job": job,
            }
        if len(results[jid]["matched_chunks"]) < 3:
            results[jid]["matched_chunks"].append({
                "chunk_id": chunk["chunk_id"],"section":chunk["section"],"similarity_score":score,"text":chunk["text"],
            })
    return sorted(results.values(), key=lambda x:x["semantic_score"], reverse=True)[:k]


def fixture(with_catalog=False):
    retriever = JobRetriever.__new__(JobRetriever)
    if with_catalog:
        retriever.chunks = json.loads((ROOT/"data/job_chunks.json").read_text(encoding="utf-8"))
        jobs = json.loads((ROOT/"data/internships.json").read_text(encoding="utf-8"))
    else:
        jobs = [dict(job_id=str(i), company=f"Example {i}", job_title="Intern", domain="Software Development",
                     work_mode="Remote", location="Example City", job_description="Test") for i in range(50)]
        retriever.chunks = [dict(job_id=j["job_id"],chunk_id=f"{j['job_id']}-{c}",section="skills",text="sample")
                            for j in jobs for c in range(1,8)]
        jobs[-1]["job_description"] = "Date Posted: 2024-01-01 Position Role Type: Hybrid Date Posted: 2024-02-01 Position Role Type: Onsite"
    retriever.jobs = {j["job_id"]:j for j in jobs}
    retriever.quarantined_job_ids = {key for key,j in retriever.jobs.items() if is_quarantined(j)}
    return retriever


class OptimizationTests(unittest.TestCase):
    def check_equivalence(self, retriever):
        before = deepcopy(retriever.chunks)
        rng = np.random.default_rng(427)
        scenarios = [rng.uniform(-1,1,len(retriever.chunks)), np.ones(len(retriever.chunks)),
                     rng.choice([-.8,0,.3,.7],len(retriever.chunks))]
        for k in [1,5,15,40,1000]:
            for scores in scenarios:
                old = baseline_rank(retriever,scores,k)
                new = retriever.rank_scores(scores,k)
                self.assertEqual(old,new)
                self.assertEqual(len({r["job_id"] for r in new}),len(new))
                self.assertFalse(any(r["job_id"] in retriever.quarantined_job_ids for r in new))
        self.assertEqual(before,retriever.chunks)

    def test_equivalence_with_ties_and_quarantine(self):
        self.check_equivalence(fixture())

    @unittest.skipUnless((ROOT/"data/job_chunks.json").exists() and (ROOT/"data/internships.json").exists(), "Local catalog/chunks unavailable")
    def test_equivalence_real_catalog(self):
        self.check_equivalence(fixture(True))

    @unittest.skipUnless((ROOT/"data/internships.json").exists(), "Local catalog unavailable")
    def test_actual_catalog_eligibility_and_matching_consistency(self):
        from app.job_matching_refinement import detect_additional_eligibility
        from app.job_ranking_engine import rank_job_candidates
        from app.skill_gap_agent import analyze_skill_gaps
        from app.internship_normalizer import normalize_internship
        jobs = json.loads((ROOT/"data/internships.json").read_text(encoding="utf-8"))
        self.assertEqual(len(jobs),150)
        self.assertEqual(sum(bool(detect_additional_eligibility(j)) for j in jobs),35)
        profile = json.loads((ROOT/"evaluation/sample_profiles.json").read_text(encoding="utf-8"))[0]["profile"]
        originals = deepcopy((profile,jobs))
        ids = {"3903877729","3901991739","3887595493","3902332069"}
        selected = [j for j in jobs if j["job_id"] in ids]
        result = rank_job_candidates(profile,[{"job":j,"semantic_score":None} for j in selected],top_k=4)
        items = result["recommendations"]
        self.assertEqual(len(items),3)
        self.assertEqual(items[-1]["job_id"],"3901991739")
        self.assertTrue(items[-1]["mandatory_eligibility_mismatch"])
        by_id = {j["job_id"]:j for j in selected}
        for row in items:
            gap = analyze_skill_gaps(profile,normalize_internship(by_id[row["job_id"]]))
            self.assertEqual(gap.summary.mandatory_eligibility_mismatch,row["mandatory_eligibility_mismatch"])
        self.assertEqual((profile,jobs),originals)

    def test_tailored_resume_prompt(self):
        self.assertEqual(detect_intents("Generate a tailored resume for this internship."),["customize_resume"])
        self.assertIn("customize_resume",detect_intents("Generate a cover letter and tailored resume for Adobe."))

    def test_company_ambiguity_lists_titles(self):
        ctx = ConversationStore().create("c","r")
        refs = [InternshipReference(job_id="1",company="Adobe",job_title="Software Intern"),
                InternshipReference(job_id="2",company="Adobe",job_title="Design Intern")]
        ids, clarification = resolve_references("Generate a cover letter for Adobe",ctx,refs)
        self.assertEqual(ids,[])
        self.assertIn("Software Intern",clarification)
        self.assertIn("Design Intern",clarification)


def benchmark():
    """CPU-only aggregation benchmark; no embedding API or ranking latency."""
    actual = (ROOT/"data/job_chunks.json").exists() and (ROOT/"data/internships.json").exists()
    r = fixture(actual)
    rng = np.random.default_rng(4)
    arrays = [rng.uniform(-1,1,len(r.chunks)) for _ in range(200)]
    old, new = [], []
    for scores in arrays:
        t = perf_counter()
        expected = baseline_rank(r,scores,15)
        old.append(perf_counter()-t)
        t = perf_counter()
        observed = r.rank_scores(scores,15)
        new.append(perf_counter()-t)
        assert observed == expected
    return {"catalog": "archived production chunks" if actual else "synthetic fixture",
            "jobs":len(r.jobs), "chunks":len(r.chunks), "queries":len(arrays),
            "top_k":15, "identical_outputs":len(arrays),
            "baseline_median_ms":round(median(old)*1000,3),
            "optimized_median_ms":round(median(new)*1000,3),
            "note":"Synthetic scores; CPU aggregation only, not semantic relevance or end-to-end latency."}


if __name__ == "__main__":
    import sys
    if "--benchmark" in sys.argv:
        print(json.dumps(benchmark(),indent=2))
    else:
        unittest.main(verbosity=2)
