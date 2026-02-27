"""
Initial schema migration

Revision ID: 001
Revises: 
Create Date: 2026-02-27

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade database schema."""
    
    # Enable UUID extension
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    
    # Create enum types
    suspension_type_enum = sa.Enum('classes', 'work', 'both', name='suspension_type_enum')
    suspension_type_enum.create(op.get_bind())
    
    level_scope_enum = sa.Enum('all', 'public', 'private', 'college', 'k12', 'eccd', name='level_scope_enum')
    level_scope_enum.create(op.get_bind())
    
    verification_status_enum = sa.Enum('pending', 'verified', 'flagged', 'retracted', name='verification_status_enum')
    verification_status_enum.create(op.get_bind())
    
    source_type_enum = sa.Enum('deped', 'mmda', 'lgu', 'news', 'pagasa', 'ndrrmc', 'pcoo', name='source_type_enum')
    source_type_enum.create(op.get_bind())
    
    correlation_type_enum = sa.Enum('confirms', 'contradicts', 'updates', name='correlation_type_enum')
    correlation_type_enum.create(op.get_bind())
    
    # Raw sources table
    op.create_table('raw_sources',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_id', sa.String(length=50), nullable=False),
        sa.Column('source_type', sa.String(length=20), nullable=False),
        sa.Column('source_url', sa.Text(), nullable=False),
        sa.Column('content_type', sa.String(length=20), nullable=True),
        sa.Column('raw_content', sa.Text(), nullable=False),
        sa.Column('extracted_text', sa.Text(), nullable=True),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('scraped_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.current_timestamp(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_raw_sources_source_id', 'raw_sources', ['source_id'], unique=False)
    op.create_index('idx_raw_sources_scraped_at', 'raw_sources', ['scraped_at'], unique=False)
    op.create_index('idx_raw_sources_metadata', 'raw_sources', ['metadata'], unique=False, postgresql_using='gin')
    
    # Suspension announcements table
    op.create_table('suspension_announcements',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('raw_source_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('region', sa.String(length=50), nullable=True),
        sa.Column('city', sa.String(length=100), nullable=False),
        sa.Column('barangays', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('suspension_type', sa.String(length=20), nullable=False),
        sa.Column('level_scope', sa.String(length=50), nullable=True),
        sa.Column('effective_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('time_start', sa.Time(), nullable=True),
        sa.Column('time_end', sa.Time(), nullable=True),
        sa.Column('is_whole_day', sa.Boolean(), nullable=True),
        sa.Column('reason', sa.String(length=100), nullable=True),
        sa.Column('typhoon_name', sa.String(length=50), nullable=True),
        sa.Column('signal_level', sa.Integer(), nullable=True),
        sa.Column('source_url', sa.Text(), nullable=False),
        sa.Column('source_tier', sa.Integer(), nullable=False),
        sa.Column('announced_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('confidence_score', sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column('verification_status', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.current_timestamp(), nullable=True),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.current_timestamp(), nullable=True),
        sa.ForeignKeyConstraint(['raw_source_id'], ['raw_sources.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_suspension_city', 'suspension_announcements', ['city'], unique=False)
    op.create_index('idx_suspension_effective_date', 'suspension_announcements', ['effective_date'], unique=False)
    op.create_index('idx_suspension_verification', 'suspension_announcements', ['verification_status', 'confidence_score'], unique=False)
    op.create_index('idx_suspension_city_date', 'suspension_announcements', ['city', 'effective_date'], unique=False)
    
    # Announcement correlations table
    op.create_table('announcement_correlations',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('primary_announcement_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('correlated_announcement_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('correlation_type', sa.String(length=20), nullable=False),
        sa.Column('confidence_delta', sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.current_timestamp(), nullable=True),
        sa.ForeignKeyConstraint(['correlated_announcement_id'], ['suspension_announcements.id'], ),
        sa.ForeignKeyConstraint(['primary_announcement_id'], ['suspension_announcements.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('primary_announcement_id != correlated_announcement_id', name='chk_no_self_correlation')
    )
    
    op.create_index('idx_correlation_primary', 'announcement_correlations', ['primary_announcement_id'], unique=False)
    op.create_index('idx_correlation_correlated', 'announcement_correlations', ['correlated_announcement_id'], unique=False)
    
    # Monitored sources table
    op.create_table('monitored_sources',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('source_type', sa.String(length=20), nullable=False),
        sa.Column('tier', sa.Integer(), nullable=False),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('scrape_method', sa.String(length=20), nullable=True),
        sa.Column('city', sa.String(length=100), nullable=True),
        sa.Column('region', sa.String(length=50), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('last_scraped_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('last_success_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('consecutive_failures', sa.Integer(), nullable=True),
        sa.Column('rate_limit_seconds', sa.Integer(), nullable=True),
        sa.Column('last_request_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('metadata', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.current_timestamp(), nullable=True),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.current_timestamp(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_monitored_source_type', 'monitored_sources', ['source_type'], unique=False)
    op.create_index('idx_monitored_tier', 'monitored_sources', ['tier'], unique=False)
    op.create_index('idx_monitored_active', 'monitored_sources', ['is_active'], unique=False)
    
    # API access logs table
    op.create_table('api_access_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('endpoint', sa.String(length=100), nullable=True),
        sa.Column('query_params', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('response_size', sa.Integer(), nullable=True),
        sa.Column('client_ip', postgresql.INET(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.current_timestamp(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('idx_api_logs_endpoint', 'api_access_logs', ['endpoint'], unique=False)
    op.create_index('idx_api_logs_created_at', 'api_access_logs', ['created_at'], unique=False)


def downgrade() -> None:
    """Downgrade database schema."""
    
    op.drop_index('idx_api_logs_created_at', table_name='api_access_logs')
    op.drop_index('idx_api_logs_endpoint', table_name='api_access_logs')
    op.drop_table('api_access_logs')
    
    op.drop_index('idx_monitored_active', table_name='monitored_sources')
    op.drop_index('idx_monitored_tier', table_name='monitored_sources')
    op.drop_index('idx_monitored_source_type', table_name='monitored_sources')
    op.drop_table('monitored_sources')
    
    op.drop_index('idx_correlation_correlated', table_name='announcement_correlations')
    op.drop_index('idx_correlation_primary', table_name='announcement_correlations')
    op.drop_table('announcement_correlations')
    
    op.drop_index('idx_suspension_city_date', table_name='suspension_announcements')
    op.drop_index('idx_suspension_verification', table_name='suspension_announcements')
    op.drop_index('idx_suspension_effective_date', table_name='suspension_announcements')
    op.drop_index('idx_suspension_city', table_name='suspension_announcements')
    op.drop_table('suspension_announcements')
    
    op.drop_index('idx_raw_sources_metadata', table_name='raw_sources')
    op.drop_index('idx_raw_sources_scraped_at', table_name='raw_sources')
    op.drop_index('idx_raw_sources_source_id', table_name='raw_sources')
    op.drop_table('raw_sources')
    
    # Drop enum types
    op.execute('DROP TYPE IF EXISTS correlation_type_enum')
    op.execute('DROP TYPE IF EXISTS source_type_enum')
    op.execute('DROP TYPE IF EXISTS verification_status_enum')
    op.execute('DROP TYPE IF EXISTS level_scope_enum')
    op.execute('DROP TYPE IF EXISTS suspension_type_enum')
