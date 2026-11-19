# -*- coding: utf-8 -*-

KEY_SELECTION_TYPE = [
    ('maintenance', 'Facility Requests'),
    ('planning', 'Planning Requests'),
    ('schedule', 'Schedule Requests'),
    ('technology', 'Technology Requests'),
    ('transportation', 'Transportation Requests'),
    ('audio', 'Audio Requests'),
]

STATES = [
    ('draft', 'Draft'),
    ('waitingfordriverassign', 'Waiting for Driver Assign'),
    ('waitingconfirmation', 'Waiting Confirmation'),
    ('waitingforapproval', 'Waiting For Approval'),
    ('pendingresolution', 'Pending Resolution'),
    ('resolved', 'Resolved'),
    ('final_upcoming', 'Finalized & Upcoming'),
    ('final_completed', 'Finalized & Completed'),
    ('cancelled', 'Cancelled'),
]

CHECKLIST = [
    'location_id',
    'stock_location_id',
    'schedule_start_date',
    'start_time',
    'end_time',
    'repeat_type',
    'schedule_end_date',
    'all_day',
    'day_mon',
    'day_tue',
    'day_wed',
    'day_thu',
    'day_fri',
    'day_sat',
    'day_sun',
]

REPEAT_TYPE = [
    ('never', 'Never'),
    ('daily', 'Daily'),
    ('weekly', 'Weekly'),
    ('monthly', 'Monthly'),
]
