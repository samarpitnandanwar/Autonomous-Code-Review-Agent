"""Shared domain enumerations."""

from enum import Enum


class RepositoryProvider(str, Enum):
    NONE = "none"
    GITHUB = "github"
    AZURE_DEVOPS = "azure_devops"
    UPLOAD = "upload"


class ProjectLifecycleStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class ProjectHealthStatus(str, Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    NO_DATA = "no_data"


class ReviewStatus(str, Enum):
    QUEUED = "queued"
    PREPARING = "preparing"
    SCANNING = "scanning"
    ANALYZING = "analyzing"
    AGGREGATING = "aggregating"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FindingSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class FindingCategory(str, Enum):
    SECURITY = "Security"
    BUG = "Bug"
    PERFORMANCE = "Performance"
    ARCHITECTURE = "Architecture"
    QUALITY = "Quality"
    DOCUMENTATION = "Documentation"
    TESTING = "Testing"


class FindingSource(str, Enum):
    STATIC_ANALYZER = "STATIC_ANALYZER"
    AI_AGENT = "AI_AGENT"


class ChatMessageRole(str, Enum):
    USER = "USER"
    ASSISTANT = "ASSISTANT"
    SYSTEM = "SYSTEM"


class ProjectActivityAction(str, Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    ARCHIVE = "ARCHIVE"
    RESTORE = "RESTORE"
    DELETE = "DELETE"
    REVIEW_STARTED = "REVIEW_STARTED"
    REVIEW_COMPLETED = "REVIEW_COMPLETED"
    REVIEW_FAILED = "REVIEW_FAILED"
    REVIEW_CANCELLED = "REVIEW_CANCELLED"
    GITHUB_CONNECTED = "GITHUB_CONNECTED"
    GITHUB_DISCONNECTED = "GITHUB_DISCONNECTED"
    GITHUB_REPOSITORY_ATTACHED = "GITHUB_REPOSITORY_ATTACHED"
    GITHUB_REVIEW_STARTED = "GITHUB_REVIEW_STARTED"
    AZURE_DEVOPS_CONNECTED = "AZURE_DEVOPS_CONNECTED"
    AZURE_DEVOPS_DISCONNECTED = "AZURE_DEVOPS_DISCONNECTED"
    AZURE_DEVOPS_REPOSITORY_ATTACHED = "AZURE_DEVOPS_REPOSITORY_ATTACHED"
    AZURE_DEVOPS_REVIEW_STARTED = "AZURE_DEVOPS_REVIEW_STARTED"


class OrganizationRole(str, Enum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"


class ProjectRole(str, Enum):
    PROJECT_ADMIN = "PROJECT_ADMIN"
    PROJECT_REVIEWER = "PROJECT_REVIEWER"
    PROJECT_VIEWER = "PROJECT_VIEWER"


class ProjectVisibility(str, Enum):
    PRIVATE = "PRIVATE"
    ORGANIZATION = "ORGANIZATION"


class OrganizationActivityAction(str, Enum):
    ORGANIZATION_CREATED = "ORGANIZATION_CREATED"
    MEMBER_INVITED = "MEMBER_INVITED"
    MEMBER_JOINED = "MEMBER_JOINED"
    MEMBER_REMOVED = "MEMBER_REMOVED"
    ROLE_CHANGED = "ROLE_CHANGED"
    TEAM_CREATED = "TEAM_CREATED"
    TEAM_UPDATED = "TEAM_UPDATED"
    TEAM_DELETED = "TEAM_DELETED"
    TEAM_MEMBER_ADDED = "TEAM_MEMBER_ADDED"
    TEAM_MEMBER_REMOVED = "TEAM_MEMBER_REMOVED"
    PROJECT_ACCESS_CHANGED = "PROJECT_ACCESS_CHANGED"
    PROJECT_CREATED = "PROJECT_CREATED"
    PROJECT_ARCHIVED = "PROJECT_ARCHIVED"
    INVITATION_REVOKED = "INVITATION_REVOKED"


class ReviewSourceProvider(str, Enum):
    NONE = "none"
    UPLOAD = "upload"
    GITHUB = "github"
    AZURE_DEVOPS = "azure_devops"


DEFAULT_REVIEW_CATEGORIES: list[str] = [
    FindingCategory.BUG.value,
    FindingCategory.SECURITY.value,
    FindingCategory.PERFORMANCE.value,
    FindingCategory.ARCHITECTURE.value,
    FindingCategory.QUALITY.value,
    FindingCategory.DOCUMENTATION.value,
    FindingCategory.TESTING.value,
]
