// Agent permission roles and component bindings (multi-agent-layer-spec.md §2.11.2, §2.11.3; plan Task 4.3).
// The principal is an agent identity whose parents are the roles in its grant. context.component is the calling
// component; context.check_component is false only when the checker asks whether any role gives the permission at all,
// so a refusal can say permission_missing or wrong_component. src/reqagent/identity/grants.py lists the same table for
// the grant document; a test keeps the two in step.

// role:task_runner
permit (principal in Role::"role:task_runner", action == Action::"read", resource == Resource::"agent_directory")
when { !context.check_component || ["task_intake", "prompt_builder", "filter", "tool_resolver", "allow_list_filter"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"read", resource == Resource::"task")
when { !context.check_component || ["working_context"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"read", resource == Resource::"checkpoints")
when { !context.check_component || ["task_intake", "checkpoint_store"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"write", resource == Resource::"checkpoints")
when { !context.check_component || ["checkpoint_store"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"write", resource == Resource::"results")
when { !context.check_component || ["result_writer"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"read", resource == Resource::"results")
when { !context.check_component || ["result_writer"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"emit", resource == Resource::"orchestrator_events")
when { !context.check_component || ["result_writer"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"write", resource == Resource::"trace")
when { !context.check_component || ["trace_emitter"].contains(context.component) };
permit (principal in Role::"role:task_runner", action == Action::"call", resource == Resource::"capability:rules.check")
when { !context.check_component || ["step_runner"].contains(context.component) };

// role:case_reader
permit (principal in Role::"role:case_reader", action == Action::"read", resource == Resource::"case_brief")
when { !context.check_component || ["working_context"].contains(context.component) };
permit (principal in Role::"role:case_reader", action == Action::"read", resource == Resource::"case_parts")
when { !context.check_component || ["working_context"].contains(context.component) };
permit (principal in Role::"role:case_reader", action == Action::"read", resource == Resource::"case_index")
when { !context.check_component || ["keyword_search", "vector_search"].contains(context.component) };
permit (principal in Role::"role:case_reader", action == Action::"read", resource == Resource::"results")
when { !context.check_component || ["working_context"].contains(context.component) };
permit (principal in Role::"role:case_reader", action == Action::"call", resource == Resource::"capability:case.search")
when { !context.check_component || ["step_runner"].contains(context.component) };

// role:feedback_reader
permit (principal in Role::"role:feedback_reader", action == Action::"read", resource == Resource::"review_feedback")
when { !context.check_component || ["working_context"].contains(context.component) };

// role:past_data_reader
permit (principal in Role::"role:past_data_reader", action == Action::"read", resource == Resource::"past_data_index")
when { !context.check_component || ["keyword_search", "vector_search"].contains(context.component) };
permit (principal in Role::"role:past_data_reader", action == Action::"call", resource == Resource::"capability:past_data.search")
when { !context.check_component || ["step_runner"].contains(context.component) };

// role:live_system_reader (bound to the tool gateway call and the connector, D21; snapshots read by the reply check, D20)
permit (principal in Role::"role:live_system_reader", action == Action::"call", resource in Resource::"live_system")
when { !context.check_component || ["tool_gateway_call", "connector"].contains(context.component) };
permit (principal in Role::"role:live_system_reader", action == Action::"write", resource == Resource::"snapshots")
when { !context.check_component || ["snapshot"].contains(context.component) };
permit (principal in Role::"role:live_system_reader", action == Action::"read", resource == Resource::"snapshots")
when { !context.check_component || ["reply_check"].contains(context.component) };
permit (principal in Role::"role:live_system_reader", action == Action::"call", resource == Resource::"capability:live_system.read")
when { !context.check_component || ["step_runner"].contains(context.component) };

// role:web_reader
permit (principal in Role::"role:web_reader", action == Action::"call", resource == Resource::"public_sources")
when { !context.check_component || ["search", "fetcher"].contains(context.component) };
permit (principal in Role::"role:web_reader", action == Action::"write", resource == Resource::"pages")
when { !context.check_component || ["page_store"].contains(context.component) };
permit (principal in Role::"role:web_reader", action == Action::"read", resource == Resource::"pages")
when { !context.check_component || ["reply_check"].contains(context.component) };
permit (principal in Role::"role:web_reader", action == Action::"call", resource == Resource::"capability:public_sources.search")
when { !context.check_component || ["step_runner"].contains(context.component) };
permit (principal in Role::"role:web_reader", action == Action::"call", resource == Resource::"capability:public_sources.fetch")
when { !context.check_component || ["step_runner"].contains(context.component) };

// role:policy_reader
permit (principal in Role::"role:policy_reader", action == Action::"read", resource == Resource::"policy_registry")
when { !context.check_component || ["policy_registry_read"].contains(context.component) };
permit (principal in Role::"role:policy_reader", action == Action::"call", resource == Resource::"capability:policy_registry.read")
when { !context.check_component || ["step_runner"].contains(context.component) };

// role:model_user
permit (principal in Role::"role:model_user", action == Action::"call", resource == Resource::"model_gateway")
when { !context.check_component || ["model_call", "rerank"].contains(context.component) };
permit (principal in Role::"role:model_user", action == Action::"call", resource == Resource::"capability:model.run")
when { !context.check_component || ["step_runner"].contains(context.component) };

// role:safety_check_user
permit (principal in Role::"role:safety_check_user", action == Action::"call", resource == Resource::"guardrails")
when { !context.check_component || ["content_check", "page_check"].contains(context.component) };

// role:knowledge_reader (plan Task K.8, D33): search knowledge collections. The collection's `readers` must also list the agent.
permit (principal in Role::"role:knowledge_reader", action == Action::"read", resource == Resource::"knowledge_index")
when { !context.check_component || ["keyword_search", "vector_search"].contains(context.component) };
permit (principal in Role::"role:knowledge_reader", action == Action::"call", resource == Resource::"capability:knowledge.search")
when { !context.check_component || ["step_runner"].contains(context.component) };

// No agent writes the case context, past data, the policy registry, configuration or the archive, whatever its roles
// (§2.11.2). No agent permission changes or deletes anything: only read, write (create), call and emit exist.
forbid (principal, action == Action::"write", resource in Resource::"protected");
