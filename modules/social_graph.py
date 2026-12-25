import io
import os

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.styles import (
    apply_plotly_theme,
    render_empty_state,
    render_footer,
    render_page_header,
)
from modules.utils.security import sanitize_spreadsheet_df

FAMILY_XLSX_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "azzubair_family.xlsx")


@st.cache_data
def _load_base_family_df() -> pd.DataFrame:
    """Load the base family dataset read-only so visitors cannot corrupt shared disk state."""
    if os.path.exists(FAMILY_XLSX_PATH):
        return pd.read_excel(FAMILY_XLSX_PATH)
    return pd.DataFrame(columns=["Name", "Parent", "Relationship"])


def _get_session_family_df() -> pd.DataFrame:
    """Return the visitor's isolated session copy of the family dataset."""
    if "session_family_df" not in st.session_state:
        st.session_state["session_family_df"] = _load_base_family_df().copy()
    return st.session_state["session_family_df"]


def _df_to_excel_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    safe_df = sanitize_spreadsheet_df(df)
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        safe_df.to_excel(writer, sheet_name="Family", index=False)
    return buf.getvalue()


def _compute_layout(graph: nx.Graph, layout_name: str) -> dict:
    if layout_name == "Kamada-Kawai":
        try:
            return nx.kamada_kawai_layout(graph)
        except Exception:
            return nx.spring_layout(graph, seed=42)
    if layout_name == "Circular":
        return nx.circular_layout(graph)
    return nx.spring_layout(graph, seed=42, k=0.45)


def family_graph() -> None:
    render_page_header(
        title="Family Graph Explorer",
        subtitle=(
            "Visualize and interactively explore Azzubair's family network using NetworkX "
            "and Plotly. Edits stay safely isolated to your current session."
        ),
        tags=["NetworkX", "Interactive Graph", "Session Sandbox"],
    )

    family_df = _get_session_family_df()

    # Drop incomplete rows cleanly before building the graph
    valid_edges = family_df.dropna(subset=["Name", "Parent"]) if not family_df.empty else family_df
    G = (
        nx.from_pandas_edgelist(valid_edges, source="Name", target="Parent", edge_attr=True)
        if not valid_edges.empty
        else nx.Graph()
    )

    # KPI Row
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Family Members", str(G.number_of_nodes()))
    k2.metric("Connections", str(G.number_of_edges()))
    components = nx.number_connected_components(G) if G.number_of_nodes() else 0
    k3.metric("Branches", str(components))
    top_hub = (
        max(G.degree, key=lambda item: item[1])[0]
        if G.number_of_nodes()
        else "—"
    )
    k4.metric("Most Connected", str(top_hub).title())

    st.space("small")

    # Add Member Form inside clean collapsible expander (session-isolated)
    with st.expander("Add a new family member (session-only)", icon=":material/person_add:", expanded=False):
        with st.form("add_family_member_form", clear_on_submit=True):
            c1, c2, c3 = st.columns([1.2, 1.2, 1])
            with c1:
                name_input = st.text_input("Member Name", placeholder="e.g., AHMAD", max_chars=60)
            with c2:
                parent_input = st.text_input("Parent Name", placeholder="e.g., AZEMAN", max_chars=60)
            with c3:
                relationship_input = st.selectbox("Relationship", ["Son", "Daughter"])

            submitted = st.form_submit_button(
                "Add to Family Graph",
                type="primary",
                icon=":material/add:",
            )
            if submitted:
                clean_name = name_input.strip().upper()
                clean_parent = parent_input.strip().upper()
                if not clean_name or not clean_parent:
                    st.warning("Please enter both Member Name and Parent Name.")
                elif clean_name == clean_parent:
                    st.warning("Member Name and Parent Name cannot be identical.")
                else:
                    new_row = pd.DataFrame(
                        [{"Name": clean_name, "Parent": clean_parent, "Relationship": relationship_input}]
                    )
                    st.session_state["session_family_df"] = pd.concat(
                        [family_df, new_row], ignore_index=True
                    )
                    st.toast(f"Added {clean_name} → {clean_parent}", icon=":material/check_circle:")
                    st.rerun()

    tab_graph, tab_editor = st.tabs([
        ":material/hub: Interactive Graph",
        ":material/edit_note: Edit Relationships",
    ])

    with tab_graph:
        if G.number_of_nodes() == 0:
            render_empty_state(
                "No family records yet",
                "Use the form above or the Edit Relationships tab to add members.",
            )
        else:
            ctrl1, ctrl2 = st.columns([1.2, 1.8], gap="medium")
            with ctrl1:
                layout_choice = st.segmented_control(
                    "Graph layout",
                    options=["Spring", "Kamada-Kawai", "Circular"],
                    default="Spring",
                    selection_mode="single",
                )
                if not layout_choice:
                    layout_choice = "Spring"
            with ctrl2:
                all_nodes = sorted(str(n) for n in G.nodes())
                focus_person = st.selectbox(
                    "Highlight member (optional)",
                    options=["None"] + all_nodes,
                    index=0,
                )

            pos = _compute_layout(G, layout_choice)

            focus_neighbors: set[str] = set()
            if focus_person != "None" and focus_person in G:
                focus_neighbors = {focus_person, *map(str, G.neighbors(focus_person))}

            edge_x, edge_y = [], []
            for u, v in G.edges():
                x0, y0 = pos[u]
                x1, y1 = pos[v]
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])

            edge_trace = go.Scatter(
                x=edge_x,
                y=edge_y,
                line=dict(width=1.0, color="rgba(148, 163, 184, 0.55)"),
                hoverinfo="none",
                mode="lines",
            )

            node_x, node_y, node_labels, node_hover, node_sizes, node_colors = [], [], [], [], [], []
            hide_crowded_labels = layout_choice == "Circular" and G.number_of_nodes() > 35
            for node in G.nodes():
                x, y = pos[node]
                deg = G.degree[node]
                node_str = str(node)
                neighbors = sorted(str(n) for n in G.neighbors(node))
                node_x.append(x)
                node_y.append(y)
                if hide_crowded_labels and node_str not in focus_neighbors and deg < 4:
                    node_labels.append("")
                else:
                    node_labels.append(node_str)
                node_hover.append(
                    f"<b>{node_str}</b><br>"
                    f"Connections: {deg}<br>"
                    f"Linked to: {', '.join(neighbors[:6])}{'...' if len(neighbors) > 6 else ''}"
                )
                node_sizes.append(min(28, 10 + deg * 2.6))

                if focus_person != "None":
                    if node_str == focus_person:
                        node_colors.append("#DC2626")
                    elif node_str in focus_neighbors:
                        node_colors.append("#0F766E")
                    else:
                        node_colors.append("rgba(148, 163, 184, 0.45)")
                else:
                    node_colors.append("#0F766E" if deg >= 4 else "#2563EB" if deg >= 2 else "#64748B")

            node_trace = go.Scatter(
                x=node_x,
                y=node_y,
                mode="markers+text",
                text=node_labels,
                hovertext=node_hover,
                hoverinfo="text",
                textposition="top center",
                textfont=dict(size=9),
                marker=dict(
                    color=node_colors,
                    size=node_sizes,
                    line=dict(width=1.5, color="#FFFFFF"),
                ),
            )

            fig = go.Figure(data=[edge_trace, node_trace])
            apply_plotly_theme(fig, height=620)
            fig.update_layout(
                showlegend=False,
                hovermode="closest",
                margin=dict(b=10, l=10, r=10, t=15),
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            )
            st.plotly_chart(fig, width="stretch")

    with tab_editor:
        ed_left, ed_mid, ed_right = st.columns([2.2, 1, 1], vertical_alignment="center")
        with ed_left:
            st.caption("Edit cells inline — changes apply only to your session and never overwrite shared data.")
        with ed_mid:
            if st.button("Reset to default", icon=":material/restart_alt:", width="stretch"):
                st.session_state["session_family_df"] = _load_base_family_df().copy()
                st.toast("Family graph reset to default", icon=":material/restart_alt:")
                st.rerun()
        with ed_right:
            st.download_button(
                label="Download (.xlsx)",
                data=_df_to_excel_bytes(family_df),
                file_name="family_graph.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                icon=":material/download:",
                width="stretch",
            )

        edited_df = st.data_editor(
            family_df,
            num_rows="dynamic",
            width="stretch",
            column_config={
                "Name": st.column_config.TextColumn("Name", required=True, max_chars=60),
                "Parent": st.column_config.TextColumn("Parent", required=True, max_chars=60),
                "Relationship": st.column_config.SelectboxColumn(
                    "Relationship", options=["Son", "Daughter"]
                ),
            },
            key="family_editor",
        )

        if not edited_df.equals(family_df):
            st.session_state["session_family_df"] = edited_df.copy()
            st.toast("Session graph updated", icon=":material/check_circle:")
            st.rerun()

    render_footer(left_text="Interactive NetworkX + Plotly Graph Explorer")
