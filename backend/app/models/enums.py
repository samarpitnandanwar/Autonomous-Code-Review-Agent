"""Shared domain enumerations."""

from enum import Enum


class RepositoryProvider(str, Enum):
    GITHUB = "github"
    AZURE_DEVOPS = "azure_devops"
    UPLOAD = "upload"


class ProjectLifecycleStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class ProjectHealthStatus(str, Enum):
    HEALTHY = "healthy"
    AT_RISK = "at_risk"
    CRITICAL = "critical"
    INACTIVE = "inactive"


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
