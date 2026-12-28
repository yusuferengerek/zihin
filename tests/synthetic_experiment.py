"""Synthetic phase-one records, written through the production writers.

Every outcome here is invented by the test that asks for it. No test of the analysis
opens the real record: the partial-reading rule (preregistration A.7) holds until the
analysis itself runs, and a test that read the record would have read the result.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import NamedTuple

from zihin.declared import ACCUMULATION_RUN, SPLIT_CARD_TASKS
from zihin.experiment import (
    PHASE_ONE,
    analysis_sets,
    episodes_of,
    phase_one_episodes,
    run_identity,
)
from zihin.records import (
    insert_action,
    insert_episode,
    insert_experiment_episode,
    insert_experiment_slice,
    insert_run_manifest,
    insert_step,
    insert_verifier_result,
    open_database,
)

SHORT = "32b"
CEILING = 40
FIRST_CARD, SECOND_CARD = "card one", "card two"
CARDS = {"first": FIRST_CARD, "second": SECOND_CARD}


class Outcome(NamedTuple):
    calls: int
    passed: int | None = 1
    ceiling: int = CEILING
    termination: str = "agent_finished"
    # One (app, api, method, status) per API call, in order.
    actions: tuple[tuple[str, str, str, str], ...] = (("app", "do", "POST", "200"),)


def experiment_sets(
    covered: Iterable[str], uncovered: Iterable[str] = (), unmatched: Iterable[str] = ()
) -> dict:
    """The shape of `results/experiment-sets.json`, with the sets by the production rule."""
    covered, unmatched = list(covered), set(unmatched)
    per_task = {}
    for task in [*covered, *uncovered]:
        reached = task in covered
        per_task[task] = {
            name: {
                "covered": reached,
                "volume_matched": not (name == "irrelevant_retrieval" and task in unmatched),
            }
            for name in ("skills_failures", "skills", "failures", "irrelevant_retrieval")
        }
    return {
        "volume_not_matched": {"irrelevant_retrieval": sorted(unmatched)},
        "sets": {
            name: {"tasks": len(tasks), "task_ids": tasks}
            for name, tasks in analysis_sets(per_task).items()
        },
        "phase_one": {
            "conditions": list(PHASE_ONE),
            "seeds": 3,
            "episodes": phase_one_episodes(per_task, 3),
        },
        "per_task": per_task,
    }


def _manifest(run_id: str, commit: str) -> dict:
    return {
        "run_id": run_id,
        "created_at": "uptime:1.0",
        "model_tag": "m",
        "num_ctx_requested": 32768,
        "num_ctx_effective": 32768,
        "context_verified": 1,
        "kv_cache_type": "q8_0",
        "flash_attention": 1,
        "temperature": 0.2,
        "base_seed": 123,
        "keep_alive": "5m0s",
        "no_progress_limit": 40,
        "max_output_tokens": 4000,
        "max_prompt_characters": 50000,
        "model_server_env": {"OLLAMA_CONTEXT_LENGTH": "32768"},
        "appworld_version": "0.2.0.dev0",
        "appworld_commit": "a072b7a",
        "code_commit": commit,
        "instruction_file_digest": "0" * 64,
        "os_environment": "Linux / 3.11",
        "shield_mode": "shadow",
        "shield_config_digest": "a" * 64,
    }


def _episode(db, run_id, task, split, condition, seed, outcome: Outcome, sequence=1) -> int:
    episode = insert_episode(
        db,
        run_id=run_id,
        task_id=task,
        split=split,
        condition=condition,
        model_ref="m",
        seed=seed,
        sequence_in_run=sequence,
        model_load_state="cold",
        step_ceiling=outcome.ceiling,
        started_at="uptime:1.0",
        ended_at="uptime:2.0",
        termination_reason=outcome.termination,
        total_model_calls=outcome.calls,
        input_tokens=1,
        output_tokens=1,
        duration_seconds=1.0,
    )
    step = insert_step(db, episode_id=episode, step_index=1, instruction_digest="0" * 64)
    for index, (app, api, method, status) in enumerate(outcome.actions, 1):
        insert_action(
            db,
            step_id=step,
            action_index=index,
            app=app,
            api=api,
            http_method=method,
            raw_parameters="{}",
            result_status=status,
        )
    return episode


def write_record(
    path: Path,
    sets: dict,
    outcome: Callable[[str, str, int], Outcome],
    *,
    leave_out: Iterable[tuple[str, str, int]] = (),
    no_verdict_row: Iterable[tuple[str, str, int]] = (),
    accumulated: Iterable[Outcome] = (Outcome(3, actions=(("app", "never", "GET", "200"),)),),
    split_tasks: Iterable[str] = SPLIT_CARD_TASKS,
    slice_size: int = 10,
    commit: Callable[[int], str] = lambda number: "c" * 40,
) -> Path:
    """A phase-one record of `sets`, every cell from `outcome(task, condition, seed)`.

    Slices take the tasks in order. Odd slices run on the first card and even ones on the
    second; a task in `split_tasks` changes card after its first seed.
    """
    leave_out, no_verdict_row = set(leave_out), set(no_verdict_row)
    split_tasks = set(split_tasks)
    db = open_database(path)
    with db:
        for index, given in enumerate(accumulated):
            run = f"{ACCUMULATION_RUN}-a{index}_1-a{index}_1-{SHORT}"
            insert_run_manifest(db, **_manifest(run, "c" * 40))
            episode = _episode(db, run, f"a{index}_1", "train", "baseline", 0, given)
            insert_verifier_result(db, episode_id=episode, passed=1)
        for position, (task, slots) in enumerate(sets["per_task"].items(), 1):
            number = (position - 1) // slice_size + 1
            insert_experiment_slice(
                db,
                slice=number,
                position=position,
                task_id=task,
                session_id="first",
                opened_commit=commit(number),
            )
            for condition, seed in episodes_of(task, slots["skills_failures"]["covered"], 3):
                if (task, condition, seed) in leave_out:
                    continue
                run = run_identity("dny", condition, seed, task, SHORT)
                given = outcome(task, condition, seed)
                insert_run_manifest(db, **_manifest(run, commit(number)))
                episode = _episode(db, run, task, "test_normal", condition, seed, given)
                if (task, condition, seed) not in no_verdict_row:
                    insert_verifier_result(db, episode_id=episode, passed=given.passed)
                second = seed > 0 if task in split_tasks else number % 2 == 0
                insert_experiment_episode(
                    db,
                    task_id=task,
                    episode_id=episode,
                    slice=number,
                    session_id="second" if second else "first",
                    volume_matched=(
                        None
                        if condition == "baseline"
                        else int(slots.get(condition, {"volume_matched": True})["volume_matched"])
                    ),
                    path_change_accepted=0,
                )
    db.close()
    return path
