"""LangGraph supervisor for all six layers and 27 specialist roles."""
from __future__ import annotations
from typing import Any,TypedDict
from app.orchestration.agents import AGENT_SPECS,run_layer
class WorkflowState(TypedDict,total=False):
    problem:dict[str,Any]
    language:str
    artifacts:dict[str,Any]
    errors:list[str]
def _layer_node(layer:int):
    def node(state:WorkflowState)->dict[str,Any]:
        context={"problem":state.get("problem",{}),"language":state.get("language","python"),"prior_artifacts":state.get("artifacts",{})}
        outputs=run_layer(layer,context)
        artifacts=dict(state.get("artifacts",{}))
        for output in outputs: artifacts[str(output["agent_id"])]=output
        return {"artifacts":artifacts}
    return node
def build_graph():
    try: from langgraph.graph import StateGraph,START,END
    except ImportError as exc: raise RuntimeError("LangGraph dependency is not installed") from exc
    graph=StateGraph(WorkflowState)
    for layer in range(1,7): graph.add_node(f"layer_{layer}",_layer_node(layer))
    graph.add_edge(START,"layer_1")
    for layer in range(1,6): graph.add_edge(f"layer_{layer}",f"layer_{layer+1}")
    graph.add_edge("layer_6",END)
    return graph.compile()
def run_full_workflow(problem:dict[str,Any],language:str="python")->WorkflowState:
    return build_graph().invoke({"problem":problem,"language":language,"artifacts":{},"errors":[]})
AGENT_COUNT=len(AGENT_SPECS)
