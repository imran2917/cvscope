from typing import TypedDict, List, Dict, Any, Optional

class InterviewState(TypedDict):

    candidate: Dict[str, Any]

    target_job: Dict[str, Any]

    interview: Dict[str, Any]

    conversation_history: List[Dict[str, str]]

    current_question: Optional[str]

    current_answer: Optional[str]

    current_evaluation: Optional[Dict[str, Any]]

    interview_phase : str

    intro_question_number : int

    question_number : int

    follow_up_count: int

    next_action: Optional[str]

    final_report: Optional[Dict[str, Any]]

    evaluation_history: List[Dict[str, Any]]

    communication_evaluation_history: List[Dict[str, Any]]
