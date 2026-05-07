import random
import time


# =============================================================================
# DOMAIN DATA CLASSES
# =============================================================================

class Submission:
    """Represents a research output submission."""
    def __init__(self, submission_id: str, data: dict):
        self.submission_id = submission_id
        self.data = data
        self.status = "pending"  # pending | accepted | rejected | revision

    def __repr__(self):
        return f"Submission(id={self.submission_id}, status={self.status})"


class ReviewerProfile:
    """Represents a reviewer in the system."""
    def __init__(self, reviewer_id: str, name: str, expertise: list, workload: int, conflicts: list):
        self.reviewer_id = reviewer_id
        self.name = name
        self.expertise = expertise
        self.workload = workload      
        self.conflicts = conflicts        
        self.assigned_submissions = []

    def __repr__(self):
        return f"Reviewer(id={self.reviewer_id}, name={self.name}, workload={self.workload})"



# VALIDATOR to validates format of submitted data
class Validator:
    """[SD-03] Validates the format of submission data."""

    def validate_format(self, data: dict) -> bool:
        """
        [SD-03] SubmissionController → Validator: validateFormat(data)
        [SD-04] Validator → SubmissionController: valid/invalid
        Checks that all required fields are present and non-empty.
        """
        print("  [Validator] validateFormat(data) called")
        required_fields = ["title", "abstract", "author", "content"]
        for field in required_fields:
            if field not in data or not data[field]:
                print(f"  [Validator] Validation FAILED: missing field '{field}'")
                return False
        print("  [Validator] Validation PASSED")
        return True


# DATABAS for Persistance and retrieval of data
class Database:
    """Simulates a persistent data store."""

    def __init__(self):
        self._submissions = {}
        self._reviewers = [
            ReviewerProfile("R001", "Alice",   ["AI", "ML"],       workload=1, conflicts=[]),
            ReviewerProfile("R002", "Bob",     ["SE", "Testing"],  workload=3, conflicts=["SUB-001"]),
            ReviewerProfile("R003", "Carol",   ["AI", "NLP"],      workload=2, conflicts=[]),
            ReviewerProfile("R004", "Dave",    ["HCI", "UX"],      workload=5, conflicts=[]),
            ReviewerProfile("R005", "Eve",     ["SE", "ML"],       workload=1, conflicts=[]),
        ]
        self._scores = {}

    def save_submission(self, data: dict) -> str:
        """
        [SD-05] SubmissionController → Database: saveSubmission(data)
        [SD-06] Database → SubmissionController: confirmation
        """
        print("  [Database] saveSubmission(data) called")
        submission_id = f"SUB-{str(len(self._submissions) + 1).zfill(3)}"
        submission = Submission(submission_id, data)
        self._submissions[submission_id] = submission
        print(f"  [Database] Submission saved with ID: {submission_id}")
        return submission_id  # confirmation

    def fetch_reviewers(self) -> list:
        """
        [SD-08] ReviewerManager → Database: fetchReviewers()
        [SD-09] Database → ReviewerManager: reviewerList
        """
        print("  [Database] fetchReviewers() called")
        return list(self._reviewers)

    def save_score(self, submission_id: str, reviewer_id: str, score: float):
        """
        [SD-17] EvaluationManager → Database: saveScore(score)
        """
        print(f"  [Database] saveScore(score={score}) called for reviewer {reviewer_id}")
        if submission_id not in self._scores:
            self._scores[submission_id] = {}
        self._scores[submission_id][reviewer_id] = score

    def get_submission(self, submission_id: str):
        return self._submissions.get(submission_id)

    def update_submission_status(self, submission_id: str, status: str):
        if submission_id in self._submissions:
            self._submissions[submission_id].status = status


# REVIEWER which Filters conflicts and workload; performs review scoring
class Reviewer:
    """
    [SD-10][SD-11] Reviewer filters conflicts and workload on behalf of ReviewerManager.
    [SD-16] Reviewer submits scores to EvaluationManager.
    """

    #Called by ReviewerManager

    def filter_conflicts(self, reviewer_list: list, submission_id: str) -> list:
        """
        [SD-10] ReviewerManager → Reviewer: filterConflicts(reviewerList)
        Removes reviewers who have a conflict with the submission.
        """
        print("  [Reviewer] filterConflicts(reviewerList) called")
        filtered = [r for r in reviewer_list if submission_id not in r.conflicts]
        print(f"  [Reviewer] Reviewers after conflict filter: {[r.reviewer_id for r in filtered]}")
        return filtered

    def check_workload(self, reviewer_list: list, max_workload: int = 3) -> list:
        """
        [SD-11] ReviewerManager → Reviewer: checkWorkload(reviewerList)
        Removes reviewers whose workload exceeds the threshold.
        """
        print("  [Reviewer] checkWorkload(reviewerList) called")
        filtered = [r for r in reviewer_list if r.workload <= max_workload]
        print(f"  [Reviewer] Reviewers after workload filter: {[r.reviewer_id for r in filtered]}")
        return filtered

    #Called by SubmissionController (assign)

    def assign_review(self, submission_id: str, reviewer: ReviewerProfile):
        """
        [SD-14] SubmissionController → Reviewer: assignReview()
        Assigns the submission to the reviewer.
        """
        print(f"  [Reviewer] assignReview() → {reviewer.name} assigned to {submission_id}")
        reviewer.assigned_submissions.append(submission_id)
        reviewer.workload += 1

    #Called during evaluation loop

    def submit_score(self, submission_id: str, reviewer: ReviewerProfile) -> float:
        """
        [SD-16] Reviewer → EvaluationManager: submitScore(score)
        Simulates a reviewer submitting their evaluation score (0–10).
        """
        score = round(random.uniform(4.0, 9.5), 2)
        print(f"  [Reviewer] {reviewer.name} submitScore(score={score}) for {submission_id}")
        return score


# REVIEWER MANAGER to coordinate reviewer selection
class ReviewerManager:
    """
    [SD-07] Handles reviewer retrieval and filtering.
    """

    def __init__(self, database: Database, reviewer: Reviewer):
        self.database = database
        self.reviewer = reviewer

    def get_available_reviewers(self, submission_id: str) -> list:
        """
        [SD-07] SubmissionController → ReviewerManager: getAvailableReviewers()
        [SD-08] ReviewerManager → Database: fetchReviewers()
        [SD-09] Database → ReviewerManager: reviewerList
        [SD-10] ReviewerManager → Reviewer: filterConflicts(reviewerList)
        [SD-11] ReviewerManager → Reviewer: checkWorkload(reviewerList)
        [SD-12] Reviewer → ReviewerManager: (return filtered list)
        [SD-13] ReviewerManager → SubmissionController: filteredReviewers
        """
        print("\n[ReviewerManager] getAvailableReviewers() called")

        reviewer_list = self.database.fetch_reviewers()

        reviewer_list = self.reviewer.filter_conflicts(reviewer_list, submission_id)

        reviewer_list = self.reviewer.check_workload(reviewer_list)

        print(f"[ReviewerManager] Returning filteredReviewers: {[r.reviewer_id for r in reviewer_list]}")
        return reviewer_list



# EVALUATION MANAGER

class EvaluationManager:
    """
    [SD-15] Manages score collection, averaging, consensus, rule application,
            and notification routing.
    """

    def __init__(self, database: Database, notification_service):
        self.database = database
        self.notification_service = notification_service
        self._scores = {}   # submission_id → {reviewer_id: score}

    def start_evaluation(self, submission_id: str, assigned_reviewers: list, reviewer: Reviewer):
        """
        [SD-15] SubmissionController → EvaluationManager: startEvaluation()
        Orchestrates the per-reviewer scoring loop and then evaluates outcome.
        """
        print(f"\n[EvaluationManager] startEvaluation() called for {submission_id}")
        self._scores[submission_id] = {}

        # [SD-16] loop [each reviewer] — reviewer submits score
        for r in assigned_reviewers:
            score = reviewer.submit_score(submission_id, r)         # [SD-16]
            self.database.save_score(submission_id, r.reviewer_id, score)  # [SD-17]
            self._scores[submission_id][r.reviewer_id] = score

        # [SD-18] EvaluationManager → EvaluationManager: calculateAverage()
        average = self._calculate_average(submission_id)

        # [SD-19] EvaluationManager → EvaluationManager: checkConsensus()
        consensus = self._check_consensus(submission_id)

        # [SD-20] EvaluationManager → EvaluationManager: applyRules()
        outcome = self._apply_rules(average, consensus)

        # [SD-21/22/23] alt [accepted | rejected | revision]
        self._route_notification(submission_id, outcome)

        return outcome

    def _calculate_average(self, submission_id: str) -> float:
        """[SD-18] calculateAverage() — internal self-call."""
        scores = list(self._scores[submission_id].values())
        average = sum(scores) / len(scores) if scores else 0.0
        print(f"  [EvaluationManager] calculateAverage() → {average:.2f}")
        return average

    def _check_consensus(self, submission_id: str) -> bool:
        """
        [SD-19] checkConsensus() — internal self-call.
        Consensus = all scores within 2.0 of each other.
        """
        scores = list(self._scores[submission_id].values())
        consensus = (max(scores) - min(scores)) <= 2.0 if len(scores) > 1 else True
        print(f"  [EvaluationManager] checkConsensus() → {consensus}")
        return consensus

    def _apply_rules(self, average: float, consensus: bool) -> str:
        """
        [SD-20] applyRules() — internal self-call.
        Decision logic:
          - average >= 7.0 AND consensus → accepted
          - average < 5.0               → rejected
          - otherwise                   → revision
        """
        if average >= 7.0 and consensus:
            outcome = "accepted"
        elif average < 5.0:
            outcome = "rejected"
        else:
            outcome = "revision"
        print(f"  [EvaluationManager] applyRules() → outcome: {outcome}")
        return outcome

    def _route_notification(self, submission_id: str, outcome: str):
        """Routes to the correct notification method based on outcome."""
        if outcome == "accepted":
            # [SD-21] alt [accepted] → notifyAcceptance()
            self.notification_service.notify_acceptance(submission_id)
        elif outcome == "rejected":
            # [SD-22] alt [rejected] → notifyRejection()
            self.notification_service.notify_rejection(submission_id)
        else:
            # [SD-23] alt [revision] → notifyRevision()
            self.notification_service.notify_revision(submission_id)


# NOTIFICATION SERVICE
class NotificationService:
    """[SD-21/22/23] Sends acceptance, rejection, or revision notifications."""

    def notify_acceptance(self, submission_id: str):
        """[SD-21] notifyAcceptance()"""
        print(f"  [NotificationService] notifyAcceptance() → {submission_id} ACCEPTED ✓")

    def notify_rejection(self, submission_id: str):
        """[SD-22] notifyRejection()"""
        print(f"  [NotificationService] notifyRejection() → {submission_id} REJECTED ✗")

    def notify_revision(self, submission_id: str):
        """[SD-23] notifyRevision()"""
        print(f"  [NotificationService] notifyRevision() → {submission_id} NEEDS REVISION ↻")


# SUBMISSION CONTROLLER
class SubmissionController:
    """
    Central controller coordinating all submission workflow steps.
    Corresponds to the SubmissionController lifeline in the sequence diagram.
    """

    def __init__(self, validator: Validator, database: Database,
                 reviewer_manager: ReviewerManager, reviewer: Reviewer,
                 evaluation_manager: EvaluationManager):
        self.validator = validator
        self.database = database
        self.reviewer_manager = reviewer_manager
        self.reviewer = reviewer
        self.evaluation_manager = evaluation_manager

    def submit(self, data: dict):
        """
        [SD-02] UI → SubmissionController: submit(data)
        Orchestrates the full workflow.
        """
        print("\n[SubmissionController] submit(data) called")

        # [SD-03] Validate format
        is_valid = self.validator.validate_format(data)

        # [SD-04] alt [invalid] → return error to UI/Researcher
        if not is_valid:
            print("[SubmissionController] → alt [invalid]: return error")
            return {"status": "error", "message": "Submission format is invalid."}

        # [SD-04] alt [valid] continues...
        print("[SubmissionController] → alt [valid]: proceeding")

        # [SD-05][SD-06] Save submission to database, receive confirmation
        submission_id = self.database.save_submission(data)

        # [SD-07] Get available reviewers from ReviewerManager
        filtered_reviewers = self.reviewer_manager.get_available_reviewers(submission_id)

        # [SD-13] filteredReviewers returned → select up to 3
        assigned_reviewers = filtered_reviewers[:3]

        # [SD-14] loop [assign reviewers] → assignReview()
        print("\n[SubmissionController] loop [assign reviewers]")
        for r in assigned_reviewers:
            self.reviewer.assign_review(submission_id, r)

        # [SD-15] startEvaluation()
        outcome = self.evaluation_manager.start_evaluation(
            submission_id, assigned_reviewers, self.reviewer
        )

        return {"status": "success", "submission_id": submission_id, "outcome": outcome}


# UI
class UI:
    """
    [SD-01] Receives researcher request.
    [SD-24] Sends final notification back to researcher.
    """

    def __init__(self, submission_controller: SubmissionController):
        self.submission_controller = submission_controller

    def submit_research_output(self, data: dict):
        """
        [SD-01] Researcher → UI: submitResearchOutput(data)
        [SD-02] UI → SubmissionController: submit(data)
        [SD-24] UI → Researcher: sendNotification()
        """
        print("=" * 60)
        print("[UI] submitResearchOutput(data) received from Researcher")

        # [SD-02] Delegate to SubmissionController
        result = self.submission_controller.submit(data)

        # [SD-24] Send final notification back to Researcher
        print("\n[UI] sendNotification() → Researcher")
        if result["status"] == "error":
            print(f"[UI] Notification: Submission FAILED — {result['message']}")
        else:
            print(f"[UI] Notification: Submission '{result['submission_id']}' "
                  f"processed → Outcome: {result['outcome'].upper()}")
        print("=" * 60)
        return result



def build_system() -> UI:
    """Wires all components together (dependency injection)."""
    notification_service = NotificationService()
    database = Database()
    validator = Validator()
    reviewer = Reviewer()
    reviewer_manager = ReviewerManager(database, reviewer)
    evaluation_manager = EvaluationManager(database, notification_service)
    submission_controller = SubmissionController(
        validator, database, reviewer_manager, reviewer, evaluation_manager
    )
    ui = UI(submission_controller)
    return ui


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

    # Test Case 2: Invalid submission (missing field)
    print("\n>>> TEST CASE 2: Invalid Submission (missing 'abstract')")
    invalid_data = {
        "title":   "Incomplete Paper",
        "author":  "J. Doe",
        "content": "Some content here"
        # 'abstract' is missing → should trigger alt [invalid]
    }
    ui.submit_research_output(invalid_data)
