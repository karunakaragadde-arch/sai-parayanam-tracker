# Requirements Document

## Introduction

The Sai Parayanam Tracker is a web-based system designed to manage and track recurring Sai Parayanam reading tasks among devotees of Sri Shirdi Sai Baba. The system facilitates the organization of devotees into groups, creation of reading cycles (daily, weekly, or monthly), selection and assignment of the 51 chapters of Sai Parayanam to chosen participants, and tracking of task completion progress across multiple reading cycles.

## Glossary

- **Sai Parayanam**: A collection of 51 chapters dedicated to Sri Shirdi Sai Baba, where chapters 16&17, 18&19, and 43&44 are considered as single combined chapters
- **Devotee**: A registered user who participates in Sai Parayanam reading
- **Community**: A top-level organization that contains multiple groups of devotees
- **Group**: A collection of 53-56 devotees within a community organized together for task assignment
- **Chapter Assignment**: The allocation of specific Sai Parayanam chapters to devotees for a reading cycle
- **Task Completion**: The act of marking a chapter reading as finished
- **Reading Cycle**: A time-bound period (daily, weekly, or monthly) during which assigned chapters should be completed
- **Reading Task**: A complete set of 51 chapter assignments for a specific reading cycle
- **System**: The Sai Parayanam Tracker application
- **Google Authentication**: OAuth-based sign-in using Google accounts
- **Group Administrator**: One of 5 devotees per group with permissions to manage their specific group operations and reading tasks
- **Community Administrator**: An administrator with permissions to manage all groups within their specific community
- **Community Super Administrator**: A super administrator within a specific community with elevated permissions for that community
- **System Super Administrator**: One of 25 system-wide administrators with access to all functionality across all communities and groups

## Requirements

### Requirement 1

**User Story:** As a devotee, I want to sign in using my Google account and view available groups to join, so that I can access the Sai Parayanam tracking system and participate in reading groups.

#### Acceptance Criteria

1. WHEN a devotee clicks the sign-in button, THE System SHALL redirect to Google OAuth authentication
2. WHEN Google authentication is successful, THE System SHALL create or retrieve the devotee's profile
3. IF Google authentication fails, THEN THE System SHALL display an error message and return to the sign-in page
4. THE System SHALL store the devotee's Google profile information including name and email
5. WHEN a devotee logs in, THE System SHALL display all available groups showing their current member count and availability status
6. THE System SHALL clearly indicate which groups are full (56 members) and which have space available
7. THE System SHALL show the devotee's current group memberships

### Requirement 2

**User Story:** As a devotee, I want to join available groups with a maximum limit of 3 groups, so that I can participate in multiple Sai Parayanam reading activities without overcommitting.

#### Acceptance Criteria

1. THE System SHALL allow devotees to join groups that have available space (less than 56 members)
2. THE System SHALL prevent devotees from joining groups that are at maximum capacity (56 members)
3. THE System SHALL enforce a maximum limit of 3 group memberships per devotee
4. THE System SHALL prevent devotees from joining additional groups once they reach the 3-group limit
5. THE System SHALL allow devotees to leave groups to make space for joining new ones
6. THE System SHALL update group member counts in real-time as devotees join or leave

### Requirement 3

**User Story:** As a system super administrator, I want to create communities and manage the overall system with 24 other system super admins having access to all functionality, so that I can oversee all communities and groups and maintain system-wide operations.

#### Acceptance Criteria

1. THE System SHALL designate exactly 25 system super administrators with system-wide access
2. THE System SHALL allow system super administrators to create, modify, and delete communities
3. THE System SHALL allow system super administrators to access and manage all communities, groups, and their operations
4. THE System SHALL allow system super administrators to create new groups within communities for devotees to join
5. THE System SHALL allow system super administrators to modify and delete groups within any community
6. THE System SHALL allow system super administrators to assign and modify community administrators, community super administrators, and group administrators
7. THE System SHALL provide system super administrators with comprehensive reporting across all communities and groups
8. THE System SHALL allow system super administrators to view and manage all devotee memberships across all communities and groups
9. THE System SHALL allow system super administrators to perform all community and group administrator functions across any community or group

### Requirement 4

**User Story:** As a community administrator or community super administrator, I want to manage all groups within my community, so that I can oversee multiple groups and coordinate Sai Parayanam reading activities at the community level.

#### Acceptance Criteria

1. THE System SHALL allow community administrators to manage all groups within their assigned community
2. THE System SHALL allow community super administrators to have elevated permissions within their assigned community
3. THE System SHALL allow community administrators to create new groups within their community
4. THE System SHALL allow community super administrators to assign and modify community administrators and group administrators for their community
5. THE System SHALL allow community administrators to assign and modify group administrators for groups in their community
6. THE System SHALL allow community administrators to view and manage devotee memberships across all groups in their community
7. THE System SHALL allow community administrators to create reading tasks for any group in their community
8. THE System SHALL allow community administrators to access reports and analytics for all groups in their community
9. THE System SHALL restrict community administrators to manage only their assigned community

### Requirement 5

**User Story:** As a group administrator, I want to manage my specific group of up to 56 devotees with 4 other group administrators, so that I can organize participants for Sai Parayanam reading with shared administrative responsibilities.

#### Acceptance Criteria

1. THE System SHALL allow group administrators to manage groups with a minimum of 53 and maximum of 56 members
2. THE System SHALL require exactly 5 administrators to be designated for each group
3. THE System SHALL allow group administrators to remove devotees from their group
4. THE System SHALL allow group administrators to update member information in their group
5. THE System SHALL restrict group administrators to manage only their assigned group
6. THE System SHALL ensure administrative permissions are shared among the 5 designated group administrators
7. THE System SHALL allow group administrators to view join requests and approve new members

### Requirement 6

**User Story:** As a group administrator or super administrator, I want to manage a list of 51 actively participating members for each group, so that I can maintain consistent participation and easily create reading tasks.

#### Acceptance Criteria

1. THE System SHALL provide a dedicated screen for administrators to select and manage 51 actively participating members from each group
2. THE System SHALL allow group administrators to manage active participants for their assigned group
3. THE System SHALL allow super administrators to manage active participants for any group
4. THE System SHALL store the selection of 51 active participants per group independently of reading task creation
5. THE System SHALL allow administrators to modify the active participant selection at any time
6. THE System SHALL display the current active participant count and allow easy identification of selected members

### Requirement 7

**User Story:** As a group administrator or super administrator, I want to create reading tasks with configurable cycles and specify whether they are repetitive or single-time with appropriate end times, so that I can manage recurring Sai Parayanam reading activities for groups with flexible scheduling.

#### Acceptance Criteria

1. THE System SHALL allow group administrators to create new reading tasks with daily, weekly, or monthly cycles for their group
2. THE System SHALL allow super administrators to create new reading tasks for any group
3. THE System SHALL provide specific functionality for creating weekly repetitive reading assignments
4. THE System SHALL allow administrators to create reading tasks on-demand whenever required
5. THE System SHALL require administrators to specify whether a reading task is repetitive or single-time during creation
6. WHEN creating repetitive reading tasks, THE System SHALL require administrators to specify an end time for the repetitive cycle
7. WHEN creating a reading task, THE System SHALL pre-populate the participant selection with the 51 actively participating members for that group
8. THE System SHALL allow administrators to modify the participant selection during reading task creation if required
8. THE System SHALL provide options for creating one-time reading tasks or recurring reading tasks
9. WHEN a recurring reading task is configured, THE System SHALL automatically create new reading cycles based on the specified frequency until the specified end time

### Requirement 8

**User Story:** As a group administrator, I want the system to automatically assign the 51 Sai Parayanam chapters (including combined chapters) to the selected 51 participants for each reading cycle, so that chapter distribution happens without manual intervention.

#### Acceptance Criteria

1. WHEN a reading task is created with selected participants, THE System SHALL automatically and randomly assign each of the 51 Sai Parayanam chapters to the 51 selected devotees
2. THE System SHALL treat chapters 16&17, 18&19, and 43&44 as single combined chapters during assignment
3. THE System SHALL ensure each selected devotee receives exactly one chapter assignment automatically
4. THE System SHALL ensure each chapter is assigned to exactly one devotee automatically
5. THE System SHALL store the chapter assignments with reading cycle information and timestamps
6. WHEN a new reading cycle begins for recurring tasks, THE System SHALL automatically reassign chapters to the selected participants
7. THE System SHALL allow administrators to manually reassign chapters from unavailable devotees to available devotees
8. THE System SHALL allow administrators to assign multiple chapters to a single devotee when other participants are unavailable due to unavoidable situations

### Requirement 9

**User Story:** As a devotee, I want to view my assigned chapter and mark it as completed, so that I can track my reading progress.

#### Acceptance Criteria

1. WHEN a devotee logs in, THE System SHALL display their assigned chapter for the current reading cycle if one exists
2. THE System SHALL provide a mechanism for devotees to mark their chapter as completed
3. WHEN a devotee marks a chapter as completed, THE System SHALL record the completion timestamp
4. THE System SHALL prevent devotees from modifying completion status of other devotees' chapters
5. THE System SHALL display reading cycle information along with chapter assignments

### Requirement 10

**User Story:** As a group administrator, I want to monitor completion status and send reminders to devotees, so that I can ensure all chapters are completed on time.

#### Acceptance Criteria

1. THE System SHALL display a progress dashboard showing all chapter assignments for current and past reading cycles in the group
2. THE System SHALL indicate which chapters have been completed and which are pending for each reading cycle
3. THE System SHALL show completion timestamps for finished chapters
4. THE System SHALL calculate and display overall group completion percentage for each reading cycle
5. THE System SHALL allow filtering of assignments by reading cycle and completion status
6. THE System SHALL provide functionality to send reminders to devotees who have not completed their assigned chapters
7. THE System SHALL allow group administrators to send custom reminder messages to specific devotees

### Requirement 11

**User Story:** As a devotee, I want to view information about my group and fellow participants, so that I can stay connected with the community.

#### Acceptance Criteria

1. THE System SHALL display group membership information to all group members
2. THE System SHALL show the names of devotees who have been assigned chapters
3. THE System SHALL display chapter assignment information without revealing completion status of others
4. THE System SHALL protect personal information beyond names and assigned chapters

### Requirement 12

**User Story:** As a devotee, I want to receive email reminders about my assigned chapter reading, so that I can complete my reading tasks on time.

#### Acceptance Criteria

1. THE System SHALL automatically send email reminders to devotees 2 days before their reading cycle deadline
2. THE System SHALL use the devotee's Google account email address for sending reminders
3. THE System SHALL include chapter assignment details and deadline information in reminder emails
4. THE System SHALL allow group administrators to manually trigger reminder emails for specific devotees
5. THE System SHALL track email delivery status and retry failed deliveries
6. THE System SHALL provide email templates that can be customized by administrators

### Requirement 13

**User Story:** As a super administrator, I want to access comprehensive reports on Sai Parayanam completion across all communities and groups, so that I can track system-wide progress and identify issues or delays.

#### Acceptance Criteria

1. THE System SHALL provide reports showing the total number of completed Sai Parayanams across all communities and groups
2. THE System SHALL display pending Parayanam groups with their current completion status organized by community
3. THE System SHALL identify and highlight communities and groups with delays or issues in completing Parayanams
4. THE System SHALL show completion rates and trends over time for all communities and groups
5. THE System SHALL provide filtering options by date range, community, group, and completion status
6. THE System SHALL generate alerts for communities and groups that are significantly behind schedule
7. THE System SHALL provide detailed analytics on reading cycle performance and devotee participation across communities