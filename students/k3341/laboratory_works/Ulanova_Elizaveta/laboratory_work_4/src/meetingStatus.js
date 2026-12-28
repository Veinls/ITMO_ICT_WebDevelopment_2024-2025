export function displayMeetingStatus(meeting, now = Date.now()) {
  if (
    meeting.approval_status === "approved" &&
    meeting.status === "planned" &&
    new Date(meeting.starts_at).getTime() <= now
  )
    return "completed";

  return meeting.status;
}
