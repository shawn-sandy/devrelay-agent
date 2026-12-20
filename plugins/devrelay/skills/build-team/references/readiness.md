# Readiness checklist

Load this file while taking stock. Walk each part of the source through these questions, the way a developer clears up a ticket before picking it up. Answer each one from the source, its plan, or the repository where you can; everything else becomes a question for the developer.

- **Data.** Where does each figure come from, and what exactly does it count or measure? Which existing query, API, or fixture supplies it, or does it need new backend work?
- **States.** What do empty, loading, error, partial, and no-access look like for this part?
- **Roles and access.** Who can see this part, and does anything change by role?
- **Privacy.** Which personal or sensitive details must never reach the page? Prefer counts and aggregates over records about individuals.
- **Layout.** For UI parts, how does the part behave on phone, tablet, and desktop? Back-end parts skip this.
- **Controls.** Which controls drive this part (date ranges, pickers, filters), and what is the default?
- **Shared files.** Which shared files does it need to change (global styles, routes, navigation, package dependencies, configuration)?
- **Done.** What does finished mean for this part, and which checks prove it?
- **Out of scope.** What does the source show that is not part of this build (placeholders, future work, review-only notes)? What does the page depend on that this task does not include, such as login or roles?

Ask only about what this build needs. Record work outside the task in the spec's **Follow-ups** section instead of asking about it or building it.

List every unanswered item in the spec's **Open questions** section. The spec cannot be approved while that section has entries, and no part starts building with an open question.
