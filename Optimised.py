import random


# DOMAIN DATA CLASSES
class Submission:
    """Represents a research output submission."""
    def __init__(self, submission_id: str, data: dict):
        self.submission_id = submission_id
        self.data = data
        self.status = "pending"

    def __repr__(self):
        return f"Submission(id={self.submission_id}, status={self.status})"


class ReviewerProfile:
    """Represents a reviewer in the system."""
    def __init__(self, reviewer_id: str, name: str, expertise: list,
                 workload: int, conflicts: list):
        self.reviewer_id = reviewer_id
        self.name = name
        self.expertise = expertise
        self.workload = workload
        self.conflicts = conflicts
        self.assigned_submissions = []

    def __repr__(self):
        return f"Reviewer(id={self.reviewer_id}, name={self.name})"


# VALIDATOR
class Validator:

    def validate_format(self, data: dict) -> bool:
        """SubmissionController → Validator: validateFormat(data)"""
        print("  [Validator] validateFormat(data) called")
        required_fields = ["title", "abstract", "author", "content"]
        for field in required_fields:
            if field not in data or not data[field]:
                print(f"  [Validator] Validation FAILED: missing field '{field}'")
                return False
        print("  [Validator] Validation PASSED")
        return True


# DATABASE
class Database:

    def __init__(self):
        self._submissions = {}
        self._reviewers = [
            ReviewerProfile("R001", "Alice", ["AI", "ML"],      workload=1, conflicts=[]),
            ReviewerProfile("R002", "Bob",   ["SE", "Testing"], workload=3, conflicts=["SUB-001"]),
            ReviewerProfile("R003", "Carol", ["AI", "NLP"],     workload=2, conflicts=[]),
            ReviewerProfile("R004", "Dave",  ["HCI", "UX"],     workload=5, conflicts=[]),
            ReviewerProfile("R005", "Eve",   ["SE", "ML"],      workload=1, conflicts=[]),
        ]
        self._scores = {}

    def save_submission(self, data: dict) -> str:
        """SubmissionController → Database: saveSubmission(data)"""
        print("  [Database] saveSubmission(data) called")
        submission_id = f"SUB-{str(len(self._submissions) + 1).zfill(3)}"
        self._submissions[submission_id] = Submission(submission_id, data)
        print(f"  [Database] Submission saved with ID: {submission_id}")
        return submission_id

    def fetch_reviewers(self) -> list:
        """ReviewerManager → Database: fetchReviewers()"""
        print("  [Database] fetchReviewers() called")
        return list(self._reviewers)

    def save_score(self, submission_id: str, reviewer_id: str, score: float):
        """EvaluationManager → Database: saveScore()"""
        print(f"  [Database] saveScore(score={score}) for reviewer {reviewer_id}")
        if submission_id not in self._scores:
            self._scores[submission_id] = {}
        self._scores[submission_id][reviewer_id] = score


# REVIEWER
class Reviewer:

    def request_score(self, submission_id: str,
                      reviewer: ReviewerProfile) -> float:
        """
        EvaluationManager → Reviewer: requestScore()
        Simulates a reviewer submitting their evaluation score.
        """
        score = round(random.uniform(4.0, 9.5), 2)
        print(f"  [Reviewer] {reviewer.name} requestScore() "
              f"score={score} for {submission_id}")
        return score


# REVIEWER MANAGER
class ReviewerManager:

    MAX_WORKLOAD = 3
    MAX_ASSIGNED = 3

    def __init__(self, database: Database):
        self.database = database

    def assign_reviewers(self, submission_id: str) -> str:
        """
        SubmissionController → ReviewerManager: assignReviewers(submissionId)
        Fetches reviewers, filters them internally, assigns up to 3, and
        returns a confirmation.
        """
        print("\n[ReviewerManager] assignReviewers() called")

        reviewer_list = self.database.fetch_reviewers()

        eligible = self._filter(reviewer_list, submission_id)

        assigned = eligible[:self.MAX_ASSIGNED]
        for r in assigned:
            r.assigned_submissions.append(submission_id)
            r.workload += 1
            print(f"  [ReviewerManager] Assigned {r.name} to {submission_id}")

        self._assigned_cache = assigned
        print(f"[ReviewerManager] assignReviewers() complete: "
              f"{[r.reviewer_id for r in assigned]}")
        return "assigned"

    def get_assigned(self) -> list:
        """Returns the most recently assigned reviewer list for evaluation."""
        return self._assigned_cache if hasattr(self, '_assigned_cache') else []

    def _filter(self, reviewer_list: list, submission_id: str) -> list:
        """
        Internal filtering: removes reviewers with conflicts or high workload.
        Previously split across two separate Reviewer class methods.
        """
        result = []
        for r in reviewer_list:
            if submission_id in r.conflicts:
                continue
            if r.workload > self.MAX_WORKLOAD:
                continue
            result.append(r)
        print(f"  [ReviewerManager] Eligible reviewers after filtering: "
              f"{[r.reviewer_id for r in result]}")
        return result


# EVALUATION MANAGER
class EvaluationManager:

    def __init__(self, database: Database):
        self.database = database

    def evaluate(self, submission_id: str,
                 assigned_reviewers: list, reviewer: Reviewer) -> str:
        """
        SubmissionController → EvaluationManager: evaluate(submissionId)
        Collects scores from each reviewer and returns the final outcome.
        """
        print(f"\n[EvaluationManager] evaluate() called for {submission_id}")
        scores = {}

        for r in assigned_reviewers:
            score = reviewer.request_score(submission_id, r)
            self.database.save_score(submission_id, r.reviewer_id, score)
            scores[r.reviewer_id] = score

        outcome = self._determine_outcome(scores)
        print(f"[EvaluationManager] evaluate() returning outcome: {outcome}")
        return outcome

    def _determine_outcome(self, scores: dict) -> str:
        """
        Private method: calculates average, checks consensus, applies rules.
        Consolidates the three baseline self-calls into one internal method.
        """
        values = list(scores.values())
        average = sum(values) / len(values) if values else 0.0
        consensus = (max(values) - min(values)) <= 2.0 if len(values) > 1 else True

        print(f"  [EvaluationManager] average={average:.2f}, consensus={consensus}")

        if average >= 7.0 and consensus:
            return "accepted"
        elif average < 5.0:
            return "rejected"
        else:
            return "revision"


# NOTIFICATION SERVICE
class NotificationService:

    def notify(self, submission_id: str, outcome: str):
        """
        UI → NotificationService: notify(submissionId, outcome)
        Single entry point replacing the three separate notification methods.
        """
        if outcome == "accepted":
            print(f"  [NotificationService] notify() → {submission_id} ACCEPTED ✓")
        elif outcome == "rejected":
            print(f"  [NotificationService] notify() → {submission_id} REJECTED ✗")
        else:
            print(f"  [NotificationService] notify() → {submission_id} NEEDS REVISION ↻")


# SUBMISSION CONTROLLER
class SubmissionController:

    def __init__(self, validator: Validator, database: Database,
                 reviewer_manager: ReviewerManager,
                 evaluation_manager: EvaluationManager):
        self.validator = validator
        self.database = database
        self.reviewer_manager = reviewer_manager
        self.evaluation_manager = evaluation_manager

    def submit(self, data: dict, reviewer: Reviewer) -> dict:
        """UI → SubmissionController: submit(data)"""
        print("\n[SubmissionController] submit(data) called")

        #Validate
        is_valid = self.validator.validate_format(data)
        if not is_valid:
            print("[SubmissionController] alt [invalid]: return error")
            return {"status": "error", "message": "Submission format is invalid."}

        print("[SubmissionController] alt [valid]: proceeding")

        #Save submission
        submission_id = self.database.save_submission(data)

        #Assign reviewers
        self.reviewer_manager.assign_reviewers(submission_id)
        assigned = self.reviewer_manager.get_assigned()

        #Evaluate
        outcome = self.evaluation_manager.evaluate(submission_id, assigned, reviewer)

        return {"status": "success", "submission_id": submission_id, "outcome": outcome}


# UI
class UI:

    def __init__(self, submission_controller: SubmissionController,
                 notification_service: NotificationService,
                 reviewer: Reviewer):
        self.submission_controller = submission_controller
        self.notification_service = notification_service
        self.reviewer = reviewer

    def submit_research_output(self, data: dict) -> dict:
        """Researcher → UI: submitResearchOutput(data)"""
        print("=" * 60)
        print("[UI] submitResearchOutput(data) received from Researcher")

        result = self.submission_controller.submit(data, self.reviewer)

        #UI → NotificationService → Researcher
        if result["status"] == "error":
            print(f"\n[UI] sendNotification() → Researcher")
            print(f"[UI] Submission FAILED: {result['message']}")
        else:
            self.notification_service.notify(
                result["submission_id"], result["outcome"]
            )
            print(f"\n[UI] sendNotification() → Researcher")
            print(f"[UI] Submission '{result['submission_id']}' "
                  f"outcome: {result['outcome'].upper()}")

        print("=" * 60)
        return result


# SYSTEM ASSEMBLY AND MAIN
def build_system() -> UI:
    """Wires all components together."""
    database             = Database()
    validator            = Validator()
    reviewer             = Reviewer()
    reviewer_manager     = ReviewerManager(database)
    evaluation_manager   = EvaluationManager(database)
    notification_service = NotificationService()
    submission_controller = SubmissionController(
        validator, database, reviewer_manager, evaluation_manager
    )
    return UI(submission_controller, notification_service, reviewer)


if __name__ == "__main__":

    ui = build_system()

    # Test Case 1: Valid submission
    print("\n>>> TEST CASE 1: Valid Submission")
    valid_data = {
        "title":    "Deep Learning for Code Review Automation",
        "abstract": "This paper proposes a novel deep learning approach...",
        "author":   "J. Smith",
        "content":  "1. Introduction\n2. Methodology\n3. Results\n4. Conclusion"
    }
    ui.submit_research_output(valid_data)

    # Test Case 2: Invalid submission
    print("\n>>> TEST CASE 2: Invalid Submission (missing 'abstract')")
    invalid_data = {
        "title":   "Incomplete Paper",
        "author":  "J. Doe",
        "content": "Some content here"
    }
    ui.submit_research_output(invalid_data)
