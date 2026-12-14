from pathlib import Path
from app.orchestration.agents import AGENT_SPECS,AGENTS
from app.quality.gates import release_decision
from app.rendering.remotion import create_project

def test_registry_has_27_unique_independent_agents():
    assert len(AGENT_SPECS)==27
    assert len({s.id for s in AGENT_SPECS})==27
    assert len(AGENTS)==27
    assert len({id(agent) for agent in AGENTS.values()})==27
    assert {s.layer for s in AGENT_SPECS}=={1,2,3,4,5,6}

def test_release_gate_fails_closed():
    result=release_decision({})
    assert result["decision"]=="blocked"
    assert len(result["failed_gates"])==8

def test_release_gate_requires_every_evidence_item():
    evidence={key:True for key in ("schema_valid","code_tests_passed","trace_verified","visual_qa_passed","audio_sync_passed","video_valid","critic_passed","evaluator_passed")}
    assert release_decision(evidence)["decision"]=="approved"
    evidence["trace_verified"]=False
    assert "trace_verified" in release_decision(evidence)["failed_gates"]

def test_remotion_project_is_generated(tmp_path:Path):
    root=create_project(tmp_path,[{"focus":"Pointers","visual":"left=0","narration":"Move left"}])
    assert (root/"src/LeetAILesson.tsx").is_file()
    assert (root/"src/index.tsx").is_file()
    assert (root/"beats.json").is_file()
