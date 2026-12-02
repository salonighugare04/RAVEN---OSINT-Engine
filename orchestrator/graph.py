from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
import logging

from .state import AgentState
from .nodes.state_initializer import state_initializer_node
from .nodes.supervisor import supervisor_node
from .nodes.scatter import scatter_node
from .nodes.gather import gather_node
from .nodes.aggregator import aggregator_node
from .nodes.critic import critic_node
from .nodes.decision import decision_node, should_continue
from .nodes.report_generator import report_generator_node
from .nodes.entity_resolution_node import entity_resolution_node
from .nodes.web_harvester import web_harvester_node
from .nodes.enrichment import enrichment_node
from .nodes.shodan_enrichment import shodan_enrichment_node
from .nodes.batch_combiner import batch_combiner_node
from orchestrator.nodes.output_refinement_node import output_refinement_node
from orchestrator.nodes.executive_summary_node import executive_summary_node
from orchestrator.nodes.pdf_report_node import pdf_report_node
from orchestrator.nodes.json_export_node import json_export_node

logger = logging.getLogger(__name__)

def should_route_after_decision(state) -> Literal["continue", "batch_complete", "finish"]:
    return should_continue(state)

def should_route_after_shodan(state: AgentState) -> Literal["batch", "single"]:
    """
    After Shodan enrichment: Go to batch_combiner or entity_resolution?
    """
    batch_mode = state.get("batch_mode", False)
    batch_searches = state.get("batch_searches", [])
    usernames = state.get("usernames", [])
    batch_index = state.get("batch_index", 0)
    
    logger.info(f"Route check (after shodan):")
    logger.info(f" batch_mode: {batch_mode}")
    if batch_mode:
        logger.info(f" searches collected: {len(batch_searches)}/{len(usernames)}")
        logger.info(f" batch_index: {batch_index}")
    
    # Batch mode: Check if all collected
    if batch_mode and len(batch_searches) >= len(usernames):
        logger.info(f"All batch searches collected → batch_combiner")
        return "batch"
    else:
        logger.info(f"↪Route → entity_resolution")
        return "single"


def create_raven_graph() -> StateGraph:
    """
    Create BATCH-AWARE RAVEN graph
    
    Handles:
    - Single username: Normal flow
    - Multiple usernames: Loops through each, then combines
    """
    
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("state_initializer", state_initializer_node)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("scatter", scatter_node)
    workflow.add_node("gather", gather_node)
    workflow.add_node("aggregator", aggregator_node)
    workflow.add_node("web_harvester", web_harvester_node)
    workflow.add_node("enrichment", enrichment_node)
    workflow.add_node("shodan_enrichment", shodan_enrichment_node)
    workflow.add_node("entity_resolution", entity_resolution_node)
    workflow.add_node("critic", critic_node)
    workflow.add_node("decision", decision_node)
    workflow.add_node("report_generator", report_generator_node)
    workflow.add_node("batch_combiner", batch_combiner_node)
    workflow.add_node("output_refinement", output_refinement_node)
    workflow.add_node("executive_summary", executive_summary_node)
    workflow.add_node("pdf_report", pdf_report_node)
    workflow.add_node("json_export", json_export_node)
    
    # Set entry point
    workflow.set_entry_point("state_initializer")
    
    # Linear flow to shodan
    workflow.add_edge("state_initializer", "supervisor")
    workflow.add_edge("supervisor", "scatter")
    workflow.add_edge("scatter", "gather")
    workflow.add_edge("gather", "aggregator")
    workflow.add_edge("aggregator", "web_harvester")
    workflow.add_edge("web_harvester", "enrichment")
    workflow.add_edge("enrichment", "entity_resolution")
    workflow.add_edge("entity_resolution", "critic")
    workflow.add_edge("critic", "decision")
    
    # Decision routing
    workflow.add_conditional_edges(
        "decision",
        should_route_after_decision,
        {
            "continue": "supervisor",           # Loop iteration
            "batch_complete": "batch_combiner", # All batch done
            "finish": "output_refinement"       # Single search done
        }
    )
    
    # After combiner
    workflow.add_edge("batch_combiner", "output_refinement")
    
    # Final flow
    workflow.add_edge("output_refinement", "executive_summary")
    workflow.add_edge("executive_summary", "pdf_report")
    workflow.add_edge("pdf_report", "json_export")
    workflow.add_edge("json_export", "report_generator")
    workflow.add_edge("report_generator", END)
    
    logger.info("Graph created with batch routing")
    
    logger.info(" RAVEN graph created with correct flow:")
    logger.info(" state_initializer → supervisor → scatter → gather")
    logger.info(" → aggregator → web_harvester → enrichment → shodan")
    logger.info(" → [batch_combiner OR entity_resolution] → critic → decision")
    logger.info(" → [loop OR output_refinement] → report_generator → END")
    
    
    return workflow


def compile_raven_graph():
    """Compile graph"""
    workflow = create_raven_graph()
    app = workflow.compile()
    logger.info(" Graph compiled")
    return app