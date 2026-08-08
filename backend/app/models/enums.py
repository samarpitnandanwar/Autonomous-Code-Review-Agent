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
    RUNNING = "running"
    COMPLETED = "completed"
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


class ProjectActivityAction(str, Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    ARCHIVE = "ARCHIVE"
    RESTORE = "RESTORE"
    DELETE = "DELETE"
    REVIEW_STARTED = "REVIEW_STARTED"
    REVIEW_COMPLETED = "REVIEW_COMPLETED"
    REVIEW_FAILED = "REVIEW_FAILED"


DEFAULT_REVIEW_CATEGORIES: list[str] = [
    FindingCategory.BUG.value,
    FindingCategory.SECURITY.value,
    FindingCategory.PERFORMANCE.value,
    FindingCategory.ARCHITECTURE.value,
    FindingCategory.QUALITY.value,
    FindingCategory.DOCUMENTATION.value,
    FindingCategory.TESTING.value,
]
