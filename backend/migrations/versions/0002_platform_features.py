"""platform features

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-14 05:14:06.322947
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


# Version 0.1 stored the same invented facts for every paper. They are removed by their
# exact text, so nothing else can be affected; re-processing a paper fills in real ones.
_MOCK_KNOWLEDGE = {
    "paper_entities": (
        "(name = 'Convolutional Neural Network' AND label = 'CONCEPT') "
        "OR (name = 'Google Research' AND label = 'ORG')"
    ),
    "paper_methods": (
        "description = 'Used a pre-trained ResNet-50 model to extract visual features.'"
    ),
    "paper_datasets": "description = 'Large scale image dataset with 1000 categories.'",
    "paper_metrics": "name = 'Accuracy' AND value = '95.4%'",
    "paper_contributions": (
        "description = 'Introduced a novel way to process images efficiently at the edge.'"
    ),
    "paper_limitations": "description = 'Requires high memory bandwidth during inference.'",
    "paper_future_work": (
        "description = 'Apply the proposed architecture to natural language tasks.'"
    ),
}
_MOCK_SECTIONS = (
    "This is an introduction to the topic.",
    "Background context for the literature review.",
    "The current state of the art involves...",
    "Comparing the various methods...",
    "In conclusion...",
)


def _clean_up_data() -> None:
    connection = op.get_bind()
    for table, condition in _MOCK_KNOWLEDGE.items():
        connection.exec_driver_sql(
            f"DELETE FROM {table} WHERE {condition.replace('%', '%%')}"
        )
    mock = {"mock": list(_MOCK_SECTIONS)}
    connection.execute(
        sa.text(
            "UPDATE literature_reviews SET status = 'failed', error = 'This review was "
            "created by an early version that only produced placeholder text. Please "
            "generate it again.' WHERE id IN "
            "(SELECT review_id FROM review_sections WHERE content = ANY(:mock))"
        ),
        mock,
    )
    connection.execute(
        sa.text("DELETE FROM review_sections WHERE content = ANY(:mock)"), mock
    )
    op.execute(
        "UPDATE papers SET processing_error = trim(substr(processing_status, 8)), "
        "processing_status = 'Failed' WHERE processing_status LIKE 'Failed:%'"
    )
    op.execute(
        "UPDATE papers SET processing_status = 'Uploaded' WHERE processing_status IS NULL"
    )
    op.execute("UPDATE papers SET is_favorite = false WHERE is_favorite IS NULL")
    # Tokens are stored hashed from now on, so the old ones cannot match any more.
    op.execute("DELETE FROM refresh_tokens")


def upgrade() -> None:
    op.create_table(
        "ai_usage",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("feature", sa.String(length=30), nullable=False),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("model", sa.String(length=80), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("prompt_chars", sa.Integer(), nullable=False),
        sa.Column("response_chars", sa.Integer(), nullable=False),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ai_usage_user_time", "ai_usage", ["user_id", "created_at"], unique=False
    )
    op.create_table(
        "gap_reports",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("stage", sa.String(length=60), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("mode", sa.String(length=20), nullable=True),
        sa.Column("paper_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("analysis", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_gap_reports_user_id"), "gap_reports", ["user_id"], unique=False
    )
    op.create_table(
        "research_projects",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_research_projects_user_id"), "research_projects", ["user_id"], unique=False
    )
    op.create_table(
        "bookmarks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("label", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_bookmarks_paper_id"), "bookmarks", ["paper_id"], unique=False)
    op.create_index(op.f("ix_bookmarks_user_id"), "bookmarks", ["user_id"], unique=False)
    op.create_table(
        "notes",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("paper_id", sa.UUID(), nullable=True),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("links", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_notes_paper_id"), "notes", ["paper_id"], unique=False)
    op.create_index(op.f("ix_notes_user_id"), "notes", ["user_id"], unique=False)
    op.create_table(
        "paper_claims",
        sa.Column("winner", sa.String(length=255), nullable=False),
        sa.Column("loser", sa.String(length=255), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_paper_claims_loser"), "paper_claims", ["loser"], unique=False)
    op.create_index(
        op.f("ix_paper_claims_paper_id"), "paper_claims", ["paper_id"], unique=False
    )
    op.create_index(
        op.f("ix_paper_claims_winner"), "paper_claims", ["winner"], unique=False
    )
    op.create_table(
        "paper_profiles",
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("problem", sa.Text(), nullable=True),
        sa.Column("objective", sa.Text(), nullable=True),
        sa.Column("methodology", sa.Text(), nullable=True),
        sa.Column("architecture", sa.Text(), nullable=True),
        sa.Column("results", sa.Text(), nullable=True),
        sa.Column("extraction_mode", sa.String(length=20), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("paper_id"),
    )
    op.create_table(
        "paper_references",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("authors", sa.Text(), nullable=True),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("doi", sa.String(), nullable=True),
        sa.Column("title_key", sa.String(), nullable=True),
        sa.Column("matched_paper_id", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(["matched_paper_id"], ["papers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_paper_references_doi"), "paper_references", ["doi"], unique=False
    )
    op.create_index(
        op.f("ix_paper_references_matched_paper_id"),
        "paper_references",
        ["matched_paper_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_paper_references_paper_id"), "paper_references", ["paper_id"], unique=False
    )
    op.create_index(
        op.f("ix_paper_references_title_key"),
        "paper_references",
        ["title_key"],
        unique=False,
    )
    op.create_table(
        "paper_tags",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("paper_id", "name", name="uq_paper_tag"),
    )
    op.create_index(op.f("ix_paper_tags_name"), "paper_tags", ["name"], unique=False)
    op.create_index(
        op.f("ix_paper_tags_paper_id"), "paper_tags", ["paper_id"], unique=False
    )
    op.create_table(
        "processing_jobs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("stage", sa.String(length=50), nullable=True),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("chunk_count", sa.Integer(), nullable=True),
        sa.Column("embedding_model", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_processing_jobs_paper_id"), "processing_jobs", ["paper_id"], unique=False
    )
    op.create_index(
        op.f("ix_processing_jobs_user_id"), "processing_jobs", ["user_id"], unique=False
    )
    op.create_table(
        "project_items",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("item_type", sa.String(length=30), nullable=False),
        sa.Column("item_id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["research_projects.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "item_type", "item_id", name="uq_project_item"),
    )
    op.create_index(
        op.f("ix_project_items_project_id"), "project_items", ["project_id"], unique=False
    )
    op.create_table(
        "project_tasks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("done", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["research_projects.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_project_tasks_project_id"), "project_tasks", ["project_id"], unique=False
    )
    op.create_table(
        "reading_events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.Column("seconds", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_reading_events_user_time",
        "reading_events",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_table(
        "reading_list_items",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("paper_id", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "paper_id", name="uq_reading_list_paper"),
    )
    op.create_index(
        op.f("ix_reading_list_items_paper_id"),
        "reading_list_items",
        ["paper_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_reading_list_items_user_id"),
        "reading_list_items",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "research_gaps",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("report_id", sa.UUID(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("gap_type", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("novelty", sa.String(length=10), nullable=False),
        sa.Column("novelty_score", sa.Float(), nullable=False),
        sa.Column("paper_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["gap_reports.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_research_gaps_report_id"), "research_gaps", ["report_id"], unique=False
    )
    op.create_table(
        "research_questions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("gap_id", sa.UUID(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("motivation", sa.Text(), nullable=False),
        sa.Column("novelty", sa.String(length=10), nullable=False),
        sa.Column("feasibility", sa.Text(), nullable=False),
        sa.Column("expected_impact", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["gap_id"], ["research_gaps.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_research_questions_gap_id"), "research_questions", ["gap_id"], unique=False
    )
    op.add_column(
        "chat_messages",
        sa.Column("citations", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column("chat_messages", sa.Column("confidence", sa.Float(), nullable=True))
    op.add_column("chat_messages", sa.Column("mode", sa.String(length=20), nullable=True))
    op.create_index(
        op.f("ix_chat_messages_session_id"), "chat_messages", ["session_id"], unique=False
    )
    op.create_index(
        op.f("ix_chat_sessions_user_id"), "chat_sessions", ["user_id"], unique=False
    )
    op.add_column(
        "collections",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
    )
    op.create_index(
        op.f("ix_collections_user_id"), "collections", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_comparisons_user_id"), "comparisons", ["user_id"], unique=False
    )
    op.create_index(
        "ix_document_chunks_fts",
        "document_chunks",
        [sa.literal_column("to_tsvector('english', chunk_text)")],
        unique=False,
        postgresql_using="gin",
    )
    op.create_index(
        op.f("ix_document_chunks_paper_id"), "document_chunks", ["paper_id"], unique=False
    )
    op.add_column("literature_reviews", sa.Column("error", sa.Text(), nullable=True))
    op.add_column(
        "literature_reviews", sa.Column("mode", sa.String(length=20), nullable=True)
    )
    op.add_column(
        "literature_reviews",
        sa.Column("citations", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_index(
        op.f("ix_literature_reviews_user_id"),
        "literature_reviews",
        ["user_id"],
        unique=False,
    )
    op.add_column("paper_contributions", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("paper_contributions", sa.Column("evidence", sa.Text(), nullable=True))
    op.create_index(
        op.f("ix_paper_contributions_paper_id"),
        "paper_contributions",
        ["paper_id"],
        unique=False,
    )
    op.add_column("paper_datasets", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("paper_datasets", sa.Column("evidence", sa.Text(), nullable=True))
    op.create_index(
        op.f("ix_paper_datasets_name"), "paper_datasets", ["name"], unique=False
    )
    op.create_index(
        op.f("ix_paper_datasets_paper_id"), "paper_datasets", ["paper_id"], unique=False
    )
    op.add_column("paper_entities", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("paper_entities", sa.Column("evidence", sa.Text(), nullable=True))
    op.create_index(
        op.f("ix_paper_entities_paper_id"), "paper_entities", ["paper_id"], unique=False
    )
    op.add_column("paper_future_work", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("paper_future_work", sa.Column("evidence", sa.Text(), nullable=True))
    op.create_index(
        op.f("ix_paper_future_work_paper_id"),
        "paper_future_work",
        ["paper_id"],
        unique=False,
    )
    op.add_column("paper_limitations", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("paper_limitations", sa.Column("evidence", sa.Text(), nullable=True))
    op.create_index(
        op.f("ix_paper_limitations_paper_id"),
        "paper_limitations",
        ["paper_id"],
        unique=False,
    )
    op.add_column("paper_methods", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("paper_methods", sa.Column("evidence", sa.Text(), nullable=True))
    op.create_index(op.f("ix_paper_methods_name"), "paper_methods", ["name"], unique=False)
    op.create_index(
        op.f("ix_paper_methods_paper_id"), "paper_methods", ["paper_id"], unique=False
    )
    op.add_column("paper_metrics", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("paper_metrics", sa.Column("evidence", sa.Text(), nullable=True))
    op.create_index(op.f("ix_paper_metrics_name"), "paper_metrics", ["name"], unique=False)
    op.create_index(
        op.f("ix_paper_metrics_paper_id"), "paper_metrics", ["paper_id"], unique=False
    )
    op.add_column(
        "papers",
        sa.Column(
            "title_is_placeholder", sa.Boolean(), server_default="false", nullable=False
        ),
    )
    op.add_column("papers", sa.Column("file_size", sa.Integer(), nullable=True))
    op.add_column("papers", sa.Column("content_hash", sa.String(length=64), nullable=True))
    op.add_column("papers", sa.Column("page_count", sa.Integer(), nullable=True))
    op.add_column(
        "papers",
        sa.Column("used_ocr", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column("papers", sa.Column("processing_error", sa.Text(), nullable=True))
    op.add_column(
        "papers", sa.Column("last_read_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.drop_index(op.f("ix_papers_doi"), table_name="papers")
    op.create_index(op.f("ix_papers_doi"), "papers", ["doi"], unique=False)
    op.create_index(
        "ix_papers_user_created", "papers", ["user_id", "created_at"], unique=False
    )
    op.create_index(
        "ix_papers_user_hash", "papers", ["user_id", "content_hash"], unique=False
    )
    op.create_index(
        "uq_papers_user_doi",
        "papers",
        ["user_id", "doi"],
        unique=True,
        postgresql_where=sa.text("doi IS NOT NULL"),
    )
    op.add_column(
        "refresh_tokens", sa.Column("rotated_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_index(
        op.f("ix_refresh_tokens_user_id"), "refresh_tokens", ["user_id"], unique=False
    )
    op.drop_constraint(
        op.f("refresh_tokens_user_id_fkey"), "refresh_tokens", type_="foreignkey"
    )
    op.create_foreign_key(
        "refresh_tokens_user_id_fkey",
        "refresh_tokens",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        op.f("ix_retrieved_chunks_message_id"),
        "retrieved_chunks",
        ["message_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_review_sections_review_id"), "review_sections", ["review_id"], unique=False
    )
    op.create_index(
        op.f("ix_saved_searches_user_id"), "saved_searches", ["user_id"], unique=False
    )
    op.add_column("search_history", sa.Column("result_count", sa.Integer(), nullable=True))
    op.create_index(
        op.f("ix_search_history_user_id"), "search_history", ["user_id"], unique=False
    )
    op.add_column("users", sa.Column("google_sub", sa.String(), nullable=True))
    op.add_column(
        "users",
        sa.Column("role", sa.String(length=20), server_default="user", nullable=False),
    )
    op.add_column(
        "users", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.alter_column("users", "hashed_password", existing_type=sa.VARCHAR(), nullable=True)
    op.execute(
        "ALTER TABLE users ALTER COLUMN preferences TYPE JSONB USING "
        "CASE WHEN preferences IS NULL THEN NULL "
        "ELSE jsonb_build_object('legacy', preferences) END"
    )
    op.create_unique_constraint("users_google_sub_key", "users", ["google_sub"])
    _clean_up_data()


def downgrade() -> None:
    # WARNING: constraint name is None; this directive will fail as
    # rendered.  Add a name, or use a naming convention; see
    # https://alembic.sqlalchemy.org/en/latest/naming.html
    op.drop_constraint("users_google_sub_key", "users", type_="unique")
    op.execute(
        "ALTER TABLE users ALTER COLUMN preferences TYPE VARCHAR USING preferences->>'legacy'"
    )
    op.alter_column("users", "hashed_password", existing_type=sa.VARCHAR(), nullable=False)
    op.drop_column("users", "updated_at")
    op.drop_column("users", "role")
    op.drop_column("users", "google_sub")
    op.drop_index(op.f("ix_search_history_user_id"), table_name="search_history")
    op.drop_column("search_history", "result_count")
    op.drop_index(op.f("ix_saved_searches_user_id"), table_name="saved_searches")
    op.drop_index(op.f("ix_review_sections_review_id"), table_name="review_sections")
    op.drop_index(op.f("ix_retrieved_chunks_message_id"), table_name="retrieved_chunks")
    # WARNING: constraint name is None; this directive will fail as
    # rendered.  Add a name, or use a naming convention; see
    # https://alembic.sqlalchemy.org/en/latest/naming.html
    op.drop_constraint("refresh_tokens_user_id_fkey", "refresh_tokens", type_="foreignkey")
    op.create_foreign_key(
        op.f("refresh_tokens_user_id_fkey"), "refresh_tokens", "users", ["user_id"], ["id"]
    )
    op.drop_index(op.f("ix_refresh_tokens_user_id"), table_name="refresh_tokens")
    op.drop_column("refresh_tokens", "rotated_at")
    op.drop_index(
        "uq_papers_user_doi",
        table_name="papers",
        postgresql_where=sa.text("doi IS NOT NULL"),
    )
    op.drop_index("ix_papers_user_hash", table_name="papers")
    op.drop_index("ix_papers_user_created", table_name="papers")
    op.drop_index(op.f("ix_papers_doi"), table_name="papers")
    op.create_index(op.f("ix_papers_doi"), "papers", ["doi"], unique=True)
    op.drop_column("papers", "last_read_at")
    op.drop_column("papers", "processing_error")
    op.drop_column("papers", "used_ocr")
    op.drop_column("papers", "page_count")
    op.drop_column("papers", "content_hash")
    op.drop_column("papers", "file_size")
    op.drop_column("papers", "title_is_placeholder")
    op.drop_index(op.f("ix_paper_metrics_paper_id"), table_name="paper_metrics")
    op.drop_index(op.f("ix_paper_metrics_name"), table_name="paper_metrics")
    op.drop_column("paper_metrics", "evidence")
    op.drop_column("paper_metrics", "page")
    op.drop_index(op.f("ix_paper_methods_paper_id"), table_name="paper_methods")
    op.drop_index(op.f("ix_paper_methods_name"), table_name="paper_methods")
    op.drop_column("paper_methods", "evidence")
    op.drop_column("paper_methods", "page")
    op.drop_index(op.f("ix_paper_limitations_paper_id"), table_name="paper_limitations")
    op.drop_column("paper_limitations", "evidence")
    op.drop_column("paper_limitations", "page")
    op.drop_index(op.f("ix_paper_future_work_paper_id"), table_name="paper_future_work")
    op.drop_column("paper_future_work", "evidence")
    op.drop_column("paper_future_work", "page")
    op.drop_index(op.f("ix_paper_entities_paper_id"), table_name="paper_entities")
    op.drop_column("paper_entities", "evidence")
    op.drop_column("paper_entities", "page")
    op.drop_index(op.f("ix_paper_datasets_paper_id"), table_name="paper_datasets")
    op.drop_index(op.f("ix_paper_datasets_name"), table_name="paper_datasets")
    op.drop_column("paper_datasets", "evidence")
    op.drop_column("paper_datasets", "page")
    op.drop_index(op.f("ix_paper_contributions_paper_id"), table_name="paper_contributions")
    op.drop_column("paper_contributions", "evidence")
    op.drop_column("paper_contributions", "page")
    op.drop_index(op.f("ix_literature_reviews_user_id"), table_name="literature_reviews")
    op.drop_column("literature_reviews", "citations")
    op.drop_column("literature_reviews", "mode")
    op.drop_column("literature_reviews", "error")
    op.drop_index(op.f("ix_document_chunks_paper_id"), table_name="document_chunks")
    op.drop_index(
        "ix_document_chunks_fts", table_name="document_chunks", postgresql_using="gin"
    )
    op.drop_index(op.f("ix_comparisons_user_id"), table_name="comparisons")
    op.drop_index(op.f("ix_collections_user_id"), table_name="collections")
    op.drop_column("collections", "created_at")
    op.drop_index(op.f("ix_chat_sessions_user_id"), table_name="chat_sessions")
    op.drop_index(op.f("ix_chat_messages_session_id"), table_name="chat_messages")
    op.drop_column("chat_messages", "mode")
    op.drop_column("chat_messages", "confidence")
    op.drop_column("chat_messages", "citations")
    op.drop_index(op.f("ix_research_questions_gap_id"), table_name="research_questions")
    op.drop_table("research_questions")
    op.drop_index(op.f("ix_research_gaps_report_id"), table_name="research_gaps")
    op.drop_table("research_gaps")
    op.drop_index(op.f("ix_reading_list_items_user_id"), table_name="reading_list_items")
    op.drop_index(op.f("ix_reading_list_items_paper_id"), table_name="reading_list_items")
    op.drop_table("reading_list_items")
    op.drop_index("ix_reading_events_user_time", table_name="reading_events")
    op.drop_table("reading_events")
    op.drop_index(op.f("ix_project_tasks_project_id"), table_name="project_tasks")
    op.drop_table("project_tasks")
    op.drop_index(op.f("ix_project_items_project_id"), table_name="project_items")
    op.drop_table("project_items")
    op.drop_index(op.f("ix_processing_jobs_user_id"), table_name="processing_jobs")
    op.drop_index(op.f("ix_processing_jobs_paper_id"), table_name="processing_jobs")
    op.drop_table("processing_jobs")
    op.drop_index(op.f("ix_paper_tags_paper_id"), table_name="paper_tags")
    op.drop_index(op.f("ix_paper_tags_name"), table_name="paper_tags")
    op.drop_table("paper_tags")
    op.drop_index(op.f("ix_paper_references_title_key"), table_name="paper_references")
    op.drop_index(op.f("ix_paper_references_paper_id"), table_name="paper_references")
    op.drop_index(
        op.f("ix_paper_references_matched_paper_id"), table_name="paper_references"
    )
    op.drop_index(op.f("ix_paper_references_doi"), table_name="paper_references")
    op.drop_table("paper_references")
    op.drop_table("paper_profiles")
    op.drop_index(op.f("ix_paper_claims_winner"), table_name="paper_claims")
    op.drop_index(op.f("ix_paper_claims_paper_id"), table_name="paper_claims")
    op.drop_index(op.f("ix_paper_claims_loser"), table_name="paper_claims")
    op.drop_table("paper_claims")
    op.drop_index(op.f("ix_notes_user_id"), table_name="notes")
    op.drop_index(op.f("ix_notes_paper_id"), table_name="notes")
    op.drop_table("notes")
    op.drop_index(op.f("ix_bookmarks_user_id"), table_name="bookmarks")
    op.drop_index(op.f("ix_bookmarks_paper_id"), table_name="bookmarks")
    op.drop_table("bookmarks")
    op.drop_index(op.f("ix_research_projects_user_id"), table_name="research_projects")
    op.drop_table("research_projects")
    op.drop_index(op.f("ix_gap_reports_user_id"), table_name="gap_reports")
    op.drop_table("gap_reports")
    op.drop_index("ix_ai_usage_user_time", table_name="ai_usage")
    op.drop_table("ai_usage")
