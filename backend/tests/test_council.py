"""Exercise the HTTP contract and both dispatch loops without model downloads."""
import threading
import time

def test_reproduction_and_recruiting_regressions():
    from collab_mas.orchestrator_bridge import RoundtableOrchestratorBridge
    adapter = FakeAdapter()
    roles = [dict(id=p.id, name=p.name, expertise=p.expertise)
             for p in adapter.personas if p.id in {"T05_research", "T06_interview", "T09_career"}]
    gate = RoundtableOrchestratorBridge._evaluate_speaker_gate(
        teachers=roles, turns=[], student_id="stu-default",
        message="我复现的基线每次运行结果不同，该怎么检查？", adapter=adapter)
    assert gate["speakers"] == ["T05_research"]
    flags = council.issues("假设你要攻读计算机硕士学位，请整理一份简历。", {"goal": "校招求职", "weeklyHours": 2})
    assert "引入了学生未提出的升学目标" in flags


import pytest
from fastapi.testclient import TestClient

from collab_mas import council
from collab_mas.frontend_api import InterviewService, _evidence_public, create_app
from test_frontend_api import FakeAdapter, request_body, token, wait_for


@pytest.mark.parametrize("orchestrated", [False, True])
def test_followup_after_completion_revises_plan_atomically(tmp_path, orchestrated):
    service = InterviewService(FakeAdapter(), tmp_path / "sessions.json")
    with TestClient(create_app(service)) as client:
        headers = token(client)
        body = dict(request_body(turns=2), orchestratorEnabled=orchestrated)
        sid = client.post("/api/v1/sessions", json=body, headers={**headers, "Idempotency-Key": "new"}).json()["id"]
        url = "/api/v1/sessions/" + sid
        first = wait_for(client, sid, headers)
        command = {"message": "原来每周八小时，现在只有两小时，周末值班。请重新排期。",
                   "expectedVersion": first["version"], "nextRoleId": "T09_career"}
        assert client.post(url + "/followup", json=command, headers=token(client)).status_code == 404
        assert client.post(url + "/followup", json={**command, "nextRoleId": "T10_wellbeing"},
                           headers=headers).status_code == 422
        assert client.post(url + "/followup", json=command, headers=headers).status_code == 202
        assert client.post(url + "/followup", json=command, headers=headers).status_code == 409
        final = wait_for(client, sid, headers)
        assert final["config"]["weeklyHours"] == 8
        assert final["turns"][:-2] == first["turns"]
        assert final["turns"][-2]["stateChanges"]
        assert final["turns"][-1]["roleId"] == "T09_career"
        assert final["progress"]["completedRounds"] == 2
        result = client.get(url + "/export", headers=headers).json()["result"]
        assert result["effectiveConstraints"]["weeklyHours"] == 2
        assert "仅工作日" in result["effectiveConstraints"]["extraConstraints"]
        assert [r["turnId"] for r in result["recommendations"]] == [final["turns"][-1]["id"]]


@pytest.mark.parametrize("orchestrated", [False, True])
def test_pause_during_generation_parks_worker_and_discards_speculative_reply(tmp_path, orchestrated):
    entered, release = threading.Event(), threading.Event()

    class BlockingAdapter(FakeAdapter):
        def speak(self, *args, **kwargs):
            first = not entered.is_set()
            entered.set()
            assert release.wait(8)
            reply, evidence = super().speak(*args, **kwargs)
            if first:
                reply["text"] = "暂停时未确认的生成结果"
            return reply, evidence

    service = InterviewService(BlockingAdapter(), tmp_path / "sessions.json")
    with TestClient(create_app(service)) as client:
        headers = token(client)
        body = dict(request_body(turns=2), orchestratorEnabled=orchestrated)
        sid = client.post("/api/v1/sessions", json=body, headers={**headers, "Idempotency-Key": "new"}).json()["id"]
        url = "/api/v1/sessions/" + sid
        try:
            assert entered.wait(3)
            first = client.get(url, headers=headers).json()
            pause = client.post(url + "/pause", headers=headers, json={"expectedVersion": first["version"]})
            assert pause.status_code == 200 and pause.json()["paused"]
        finally:
            release.set()
        deadline = time.monotonic() + 3
        while not service.records[sid].parked and time.monotonic() < deadline:
            time.sleep(.01)
        assert service.records[sid].parked
        paused = client.get(url, headers=headers).json()
        assert paused["turns"] == first["turns"]
        restored = type(service.records[sid]).restore(service.records[sid].persisted())
        assert restored.parked and restored.paused
        assert not restored.evidence
        assert client.post(url + "/resume", headers=headers,
                           json={"expectedVersion": first["version"]}).status_code == 409
        assert client.post(url + "/resume", headers=headers,
                           json={"expectedVersion": paused["version"]}).status_code == 202
        final = wait_for(client, sid, headers)
        assert not final["paused"]
        assert [t["round"] for t in final["turns"] if t["roleId"] == "stu-default"] == [1, 2]
        assert all("未确认的生成结果" not in t["text"] for t in final["turns"])


def test_constraints_and_rejected_role_claims():
    cfg = dict(request_body()["config"], goal="下周前端面试，怎么复习？")
    active = council.active_config(cfg, [], "stu-default")
    assert "最近节点：下周前端面试" in active["constraints"]
    assert council.update(active, "如果每周只有两小时，周末值班呢？") == active
    rev = council.update(active, "每周改为两小时，周六周日都必须值班")
    assert rev["weeklyHours"] == 2 and "仅工作日" in rev["constraints"]
    assert "任务合计超出可用时间" in council.issues("先练习90分钟，另用45分钟记录结果。", rev)
    assert "使用了不可用时段" in council.issues("周六整理清单。", rev)
    assert not council.issues("每周共两小时，取消周末计划，工作日练习两次45分钟并记录结果。", rev)
    assert council.role_issues("检查简历中有无岗位要求。", "T05_research")
    assert "暂缓" in council.backup("T05_research", rev)
    empty = council.update(rev, "我这周只有零小时。")
    assert "暂无可用时间" in empty["constraints"]
    assert "暂无可用时间" not in council.update(empty, "现在每周有3小时")["constraints"]


def test_evidence_projection_hides_unverified_or_private_text():
    src = dict(kb_scope="public_admissions", mentor_response="段落正文", source_url="https://example.com/")
    assert _evidence_public(src)["status"] == "pending"
    src["source_url"] += "2026/notice"
    assert _evidence_public(src)["provenance"] == "retrieved"
    for extra in ({"status": "pending"}, {"status": "restricted"}, {"kb_scope": "private"}):
        projected = _evidence_public({**src, **extra})
        assert "excerpt" not in projected and "sourceUrl" not in projected


def test_two_teachers_share_one_budget_and_can_only_reuse_the_first_task():
    config = council.update(request_body()["config"], "现在只剩工作日两个晚上，各一小时。")
    assert config["weeklyHours"] == 2
    turns = [{"roleId": "stu-default", "text": "请排期"},
             {"roleId": "T05_research", "text": "先用90分钟复现一次样例，记录结果。"}]
    assert council.shared_budget(config, turns, "stu-default", "T09_career", "再用30分钟整理简历。") is None
    revised = council.shared_budget(config, turns, "stu-default", "T09_career", "再用60分钟整理简历。")
    assert "不再增加时间" in revised and council.task_minutes(revised) == 0
    assert council.shared_budget(config, turns + [turns[0]], "stu-default", "T09_career", "用60分钟整理简历。") is None
