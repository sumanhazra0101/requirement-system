// Roles for people around an agent (multi-agent-layer-spec.md §2.11.5; plan Task 4.3, decision M8).
// The principal is a person whose parents are their roles. context.author is the person who made the change, or the
// submitter of the case being approved.

permit (principal in Role::"agent_owner", action == Action::"approve_agent", resource);
permit (principal in Role::"config_maintainer", action == Action::"propose_agent", resource);
permit (principal in Role::"agent_owner", action == Action::"propose_agent", resource);
permit (principal in Role::"agent_owner", action in [Action::"pause_agent", Action::"resume_agent"], resource);
permit (principal in Role::"platform_admin", action in [Action::"pause_agent", Action::"resume_agent"], resource);
permit (principal in Role::"requirement_owner", action == Action::"approve_case", resource);
permit (principal in Role::"auditor", action == Action::"read", resource);

// Separation of duties: nobody approves their own change, and the submitter does not approve their own case (M8).
forbid (principal, action in [Action::"approve_agent", Action::"approve_case"], resource)
when { context has author && context.author == principal };

// An auditor reads; it never changes anything.
forbid (principal in Role::"auditor", action, resource) unless { action == Action::"read" };
