# System Architecture Analysis

## Overview

- **Project**: /home/tom/github/semcod/llx/llx
- **Primary Language**: python
- **Languages**: python: 138
- **Analysis Mode**: static
- **Total Functions**: 1005
- **Total Classes**: 164
- **Modules**: 138
- **Entry Points**: 0

## Architecture by Module

### tools.config_manager
- **Functions**: 45
- **Classes**: 1
- **File**: `config_manager.py`

### tools.vscode_manager
- **Functions**: 38
- **Classes**: 1
- **File**: `vscode_manager.py`

### orchestration.routing.engine
- **Functions**: 38
- **Classes**: 1
- **File**: `engine.py`

### tools.model_manager
- **Functions**: 36
- **Classes**: 1
- **File**: `model_manager.py`

### prellm.trace
- **Functions**: 29
- **Classes**: 2
- **File**: `trace.py`

### orchestration.llm.orchestrator
- **Functions**: 28
- **Classes**: 1
- **File**: `orchestrator.py`

### cli.app
- **Functions**: 28
- **File**: `app.py`

### tools.health_checker
- **Functions**: 27
- **Classes**: 1
- **File**: `health_checker.py`

### orchestration.vscode.orchestrator
- **Functions**: 27
- **Classes**: 1
- **File**: `orchestrator.py`

### tools.ai_tools_manager
- **Functions**: 25
- **Classes**: 1
- **File**: `ai_tools_manager.py`

### tools.docker_manager
- **Functions**: 24
- **Classes**: 1
- **File**: `docker_manager.py`

### analysis.collector
- **Functions**: 21
- **Classes**: 1
- **File**: `collector.py`

### orchestration.queue.manager
- **Functions**: 21
- **Classes**: 1
- **File**: `manager.py`

### orchestration.session.manager
- **Functions**: 20
- **Classes**: 1
- **File**: `manager.py`

### planfile.generate_strategy
- **Functions**: 19
- **File**: `generate_strategy.py`

### prellm.pipeline
- **Functions**: 18
- **Classes**: 5
- **File**: `pipeline.py`

### orchestration.instances.manager
- **Functions**: 18
- **Classes**: 1
- **File**: `manager.py`

### prellm.env_config
- **Functions**: 17
- **Classes**: 1
- **File**: `env_config.py`

### orchestration.ratelimit.limiter
- **Functions**: 17
- **Classes**: 1
- **File**: `limiter.py`

### prellm.context.user_memory
- **Functions**: 15
- **Classes**: 1
- **File**: `user_memory.py`

## Key Entry Points

Main execution flows into the system:

## Process Flows

Key execution flows identified:

## Key Classes

### orchestration.routing.engine.RoutingEngine
> Intelligent routing engine for LLM and VS Code requests.
- **Methods**: 38
- **Key Methods**: orchestration.routing.engine.RoutingEngine.__init__, orchestration.routing.engine.RoutingEngine.load_config, orchestration.routing.engine.RoutingEngine.save_config, orchestration.routing.engine.RoutingEngine.route_request, orchestration.routing.engine.RoutingEngine._get_candidates, orchestration.routing.engine.RoutingEngine._get_llm_candidates, orchestration.routing.engine.RoutingEngine._get_vscode_candidates, orchestration.routing.engine.RoutingEngine._get_ai_tools_candidates, orchestration.routing.engine.RoutingEngine._filter_candidates, orchestration.routing.engine.RoutingEngine._filter_by_rate_limits

### tools.config_manager.ConfigManager
> Manages llx configuration files and settings.
- **Methods**: 30
- **Key Methods**: tools.config_manager.ConfigManager.__init__, tools.config_manager.ConfigManager.load_config, tools.config_manager.ConfigManager.save_config, tools.config_manager.ConfigManager._load_env_file, tools.config_manager.ConfigManager._save_env_file, tools.config_manager.ConfigManager.create_default_env, tools.config_manager.ConfigManager.update_env_var, tools.config_manager.ConfigManager.get_env_var, tools.config_manager.ConfigManager.validate_env_config, tools.config_manager.ConfigManager.get_llx_config

### orchestration.llm.orchestrator.LLMOrchestrator
> Orchestrates multiple LLM providers and models with intelligent routing.
- **Methods**: 28
- **Key Methods**: orchestration.llm.orchestrator.LLMOrchestrator.__init__, orchestration.llm.orchestrator.LLMOrchestrator.load_config, orchestration.llm.orchestrator.LLMOrchestrator.save_config, orchestration.llm.orchestrator.LLMOrchestrator._create_default_config, orchestration.llm.orchestrator.LLMOrchestrator.start, orchestration.llm.orchestrator.LLMOrchestrator.stop, orchestration.llm.orchestrator.LLMOrchestrator.add_provider, orchestration.llm.orchestrator.LLMOrchestrator.remove_provider, orchestration.llm.orchestrator.LLMOrchestrator.add_model, orchestration.llm.orchestrator.LLMOrchestrator.complete_request

### orchestration.vscode.orchestrator.VSCodeOrchestrator
> Orchestrates multiple VS Code instances with intelligent management.
- **Methods**: 27
- **Key Methods**: orchestration.vscode.orchestrator.VSCodeOrchestrator.__init__, orchestration.vscode.orchestrator.VSCodeOrchestrator.load_config, orchestration.vscode.orchestrator.VSCodeOrchestrator.save_config, orchestration.vscode.orchestrator.VSCodeOrchestrator._create_default_config, orchestration.vscode.orchestrator.VSCodeOrchestrator.start, orchestration.vscode.orchestrator.VSCodeOrchestrator.stop, orchestration.vscode.orchestrator.VSCodeOrchestrator.add_account, orchestration.vscode.orchestrator.VSCodeOrchestrator.remove_account, orchestration.vscode.orchestrator.VSCodeOrchestrator.create_instance, orchestration.vscode.orchestrator.VSCodeOrchestrator.remove_instance

### tools.model_manager.ModelManager
> Manages local Ollama models and llx configurations.
- **Methods**: 24
- **Key Methods**: tools.model_manager.ModelManager.__init__, tools.model_manager.ModelManager.check_ollama_running, tools.model_manager.ModelManager.check_llx_running, tools.model_manager.ModelManager.get_ollama_models, tools.model_manager.ModelManager.get_llx_models, tools.model_manager.ModelManager.pull_model, tools.model_manager.ModelManager.remove_model, tools.model_manager.ModelManager.test_model, tools.model_manager.ModelManager.test_llx_model, tools.model_manager.ModelManager.get_model_info

### tools.ai_tools_manager.AIToolsManager
> Manages AI tools container and operations.
- **Methods**: 22
- **Key Methods**: tools.ai_tools_manager.AIToolsManager.__init__, tools.ai_tools_manager.AIToolsManager.is_container_running, tools.ai_tools_manager.AIToolsManager.start_ai_tools, tools.ai_tools_manager.AIToolsManager.stop_ai_tools, tools.ai_tools_manager.AIToolsManager.restart_ai_tools, tools.ai_tools_manager.AIToolsManager.access_shell, tools.ai_tools_manager.AIToolsManager.execute_command, tools.ai_tools_manager.AIToolsManager._get_service_statuses, tools.ai_tools_manager.AIToolsManager._get_tool_statuses, tools.ai_tools_manager.AIToolsManager._get_workspace_status

### tools.vscode_manager.VSCodeManager
> Manages VS Code server with AI extensions.
- **Methods**: 22
- **Key Methods**: tools.vscode_manager.VSCodeManager.__init__, tools.vscode_manager.VSCodeManager.is_vscode_running, tools.vscode_manager.VSCodeManager.start_vscode, tools.vscode_manager.VSCodeManager.stop_vscode, tools.vscode_manager.VSCodeManager.restart_vscode, tools.vscode_manager.VSCodeManager.wait_for_vscode_ready, tools.vscode_manager.VSCodeManager.check_vscode_health, tools.vscode_manager.VSCodeManager.get_vscode_url, tools.vscode_manager.VSCodeManager.get_vscode_password, tools.vscode_manager.VSCodeManager.install_extensions

### prellm.trace.TraceRecorder
> Records execution trace and generates markdown documentation.
- **Methods**: 21
- **Key Methods**: prellm.trace.TraceRecorder.start, prellm.trace.TraceRecorder.stop, prellm.trace.TraceRecorder.step, prellm.trace.TraceRecorder.set_result, prellm.trace.TraceRecorder.total_duration_ms, prellm.trace.TraceRecorder._generate_markdown_header, prellm.trace.TraceRecorder._generate_markdown_config, prellm.trace.TraceRecorder._generate_markdown_step_details, prellm.trace.TraceRecorder._generate_markdown_decision_path, prellm.trace.TraceRecorder._generate_markdown_result

### orchestration.queue.manager.QueueManager
> Manages multiple request queues with intelligent prioritization.
- **Methods**: 21
- **Key Methods**: orchestration.queue.manager.QueueManager.__init__, orchestration.queue.manager.QueueManager.load_queues, orchestration.queue.manager.QueueManager.save_queues, orchestration.queue.manager.QueueManager.start, orchestration.queue.manager.QueueManager.stop, orchestration.queue.manager.QueueManager.add_queue, orchestration.queue.manager.QueueManager.remove_queue, orchestration.queue.manager.QueueManager.enqueue_request, orchestration.queue.manager.QueueManager.dequeue_request, orchestration.queue.manager.QueueManager.complete_request

### orchestration.session.manager.SessionManager
> Manages multiple sessions with intelligent scheduling and rate limiting.
- **Methods**: 20
- **Key Methods**: orchestration.session.manager.SessionManager.__init__, orchestration.session.manager.SessionManager.load_sessions, orchestration.session.manager.SessionManager.save_sessions, orchestration.session.manager.SessionManager.create_session, orchestration.session.manager.SessionManager.remove_session, orchestration.session.manager.SessionManager.get_available_session, orchestration.session.manager.SessionManager.request_session, orchestration.session.manager.SessionManager.release_session, orchestration.session.manager.SessionManager.get_session_status, orchestration.session.manager.SessionManager.list_sessions

### prellm.pipeline.PromptPipeline
> Generic pipeline — executes a sequence of LLM + algorithmic steps.

Usage:
    pipeline = PromptPipe
- **Methods**: 18
- **Key Methods**: prellm.pipeline.PromptPipeline.__init__, prellm.pipeline.PromptPipeline.from_yaml, prellm.pipeline.PromptPipeline.execute, prellm.pipeline.PromptPipeline._execute_llm_step, prellm.pipeline.PromptPipeline._execute_algo_step, prellm.pipeline.PromptPipeline._gather_inputs, prellm.pipeline.PromptPipeline._build_user_message, prellm.pipeline.PromptPipeline._evaluate_condition, prellm.pipeline.PromptPipeline.register_algo_handler, prellm.pipeline.PromptPipeline._algo_domain_rule_matcher

### tools.docker_manager.DockerManager
> Manages Docker containers for llx ecosystem.
- **Methods**: 18
- **Key Methods**: tools.docker_manager.DockerManager.__init__, tools.docker_manager.DockerManager.get_compose_cmd, tools.docker_manager.DockerManager.run_compose_cmd, tools.docker_manager.DockerManager.start_environment, tools.docker_manager.DockerManager.stop_environment, tools.docker_manager.DockerManager.restart_service, tools.docker_manager.DockerManager.get_service_status, tools.docker_manager.DockerManager.get_service_logs, tools.docker_manager.DockerManager.check_service_health, tools.docker_manager.DockerManager.wait_for_service

### orchestration.instances.manager.InstanceManager
> Manages multiple Docker instances with intelligent allocation and monitoring.
- **Methods**: 18
- **Key Methods**: orchestration.instances.manager.InstanceManager.__init__, orchestration.instances.manager.InstanceManager.load_instances, orchestration.instances.manager.InstanceManager.save_instances, orchestration.instances.manager.InstanceManager.create_instance, orchestration.instances.manager.InstanceManager.start_instance, orchestration.instances.manager.InstanceManager.stop_instance, orchestration.instances.manager.InstanceManager.remove_instance, orchestration.instances.manager.InstanceManager.get_available_instance, orchestration.instances.manager.InstanceManager.use_instance, orchestration.instances.manager.InstanceManager.get_instance_status

### orchestration.ratelimit.limiter.RateLimiter
> Manages rate limiting for multiple providers and accounts.
- **Methods**: 17
- **Key Methods**: orchestration.ratelimit.limiter.RateLimiter.__init__, orchestration.ratelimit.limiter.RateLimiter.load_limits, orchestration.ratelimit.limiter.RateLimiter.save_limits, orchestration.ratelimit.limiter.RateLimiter._create_default_limits, orchestration.ratelimit.limiter.RateLimiter.add_limit, orchestration.ratelimit.limiter.RateLimiter.remove_limit, orchestration.ratelimit.limiter.RateLimiter.check_rate_limit, orchestration.ratelimit.limiter.RateLimiter.record_request, orchestration.ratelimit.limiter.RateLimiter.release_request, orchestration.ratelimit.limiter.RateLimiter.get_status

### tools.health_checker.HealthChecker
> Comprehensive health monitoring for llx ecosystem.
- **Methods**: 15
- **Key Methods**: tools.health_checker.HealthChecker.__init__, tools.health_checker.HealthChecker._build_service_result, tools.health_checker.HealthChecker._check_redis_health, tools.health_checker.HealthChecker._populate_service_details, tools.health_checker.HealthChecker._check_http_health, tools.health_checker.HealthChecker.check_service_health, tools.health_checker.HealthChecker.check_container_health, tools.health_checker.HealthChecker.check_system_resources, tools.health_checker.HealthChecker.check_filesystem_health, tools.health_checker.HealthChecker.check_network_connectivity

### prellm.context.user_memory.UserMemory
> Stores user query history and learned preferences.

Usage:
    # SQLite (default, no extra deps)
   
- **Methods**: 15
- **Key Methods**: prellm.context.user_memory.UserMemory.__init__, prellm.context.user_memory.UserMemory._init_sqlite, prellm.context.user_memory.UserMemory._init_chromadb, prellm.context.user_memory.UserMemory.add_interaction, prellm.context.user_memory.UserMemory.get_recent_context, prellm.context.user_memory.UserMemory.get_user_preferences, prellm.context.user_memory.UserMemory.set_preference, prellm.context.user_memory.UserMemory.clear, prellm.context.user_memory.UserMemory.export_session, prellm.context.user_memory.UserMemory.import_session

### prellm.context.sensitive_filter.SensitiveDataFilter
> Classifies and filters sensitive data from context before LLM calls.
- **Methods**: 14
- **Key Methods**: prellm.context.sensitive_filter.SensitiveDataFilter.__init__, prellm.context.sensitive_filter.SensitiveDataFilter._load_rules, prellm.context.sensitive_filter.SensitiveDataFilter.classify_key, prellm.context.sensitive_filter.SensitiveDataFilter.classify_value, prellm.context.sensitive_filter.SensitiveDataFilter.filter_dict, prellm.context.sensitive_filter.SensitiveDataFilter.filter_context_for_large_llm, prellm.context.sensitive_filter.SensitiveDataFilter.sanitize_text, prellm.context.sensitive_filter.SensitiveDataFilter.get_filter_report, prellm.context.sensitive_filter.SensitiveDataFilter._filter_dict_item, prellm.context.sensitive_filter.SensitiveDataFilter._filter_env_var_item

### prellm.context.codebase_indexer.CodebaseIndexer
> Index a codebase using tree-sitter for AST-based symbol extraction.

Usage:
    indexer = CodebaseIn
- **Methods**: 14
- **Key Methods**: prellm.context.codebase_indexer.CodebaseIndexer.__init__, prellm.context.codebase_indexer.CodebaseIndexer._check_tree_sitter, prellm.context.codebase_indexer.CodebaseIndexer.index_directory, prellm.context.codebase_indexer.CodebaseIndexer._index_file, prellm.context.codebase_indexer.CodebaseIndexer._extract_with_tree_sitter, prellm.context.codebase_indexer.CodebaseIndexer._get_parser, prellm.context.codebase_indexer.CodebaseIndexer._walk_tree, prellm.context.codebase_indexer.CodebaseIndexer._get_line, prellm.context.codebase_indexer.CodebaseIndexer._extract_with_regex, prellm.context.codebase_indexer.CodebaseIndexer._extract_imports

### prellm.analyzers.context_engine.ContextEngine
> Collects context from environment, git, and system for prompt enrichment.

Used by both core Prellm 
- **Methods**: 13
- **Key Methods**: prellm.analyzers.context_engine.ContextEngine.__init__, prellm.analyzers.context_engine.ContextEngine.gather, prellm.analyzers.context_engine.ContextEngine.enrich_prompt, prellm.analyzers.context_engine.ContextEngine.gather_runtime, prellm.analyzers.context_engine.ContextEngine._auto_collect_env, prellm.analyzers.context_engine.ContextEngine._gather_process, prellm.analyzers.context_engine.ContextEngine._gather_locale, prellm.analyzers.context_engine.ContextEngine._gather_network, prellm.analyzers.context_engine.ContextEngine._gather_env, prellm.analyzers.context_engine.ContextEngine._gather_git

### prellm.query_decomposer.QueryDecomposer
> Decomposes user queries using a small LLM before routing to a large model.

Supports 5 strategies:
 
- **Methods**: 10
- **Key Methods**: prellm.query_decomposer.QueryDecomposer.__init__, prellm.query_decomposer.QueryDecomposer.decompose, prellm.query_decomposer.QueryDecomposer._classify, prellm.query_decomposer.QueryDecomposer._structure, prellm.query_decomposer.QueryDecomposer._split, prellm.query_decomposer.QueryDecomposer._enrich, prellm.query_decomposer.QueryDecomposer._compose, prellm.query_decomposer.QueryDecomposer._match_domain_rule, prellm.query_decomposer.QueryDecomposer._auto_select_strategy, prellm.query_decomposer.QueryDecomposer._find_missing_fields

## Data Transformation Functions

Key functions that process and transform data:

### examples.utils.TaskQueue.process
> Process all tasks in queue.
- **Output to**: os.remove, print, os.path.exists, print, open

### prellm.cli_config._format_config_sections
> Group config entries into categorized sections for display.
- **Output to**: entries.items, None.append, None.append, var.startswith, None.append

### prellm.cli.process
> Execute a DevOps process chain.
- **Output to**: app.command, typer.Argument, typer.Option, typer.Option, typer.Option

### prellm.env_config._parse_env_line
> Parse a single .env line. Returns (key, value) or None if invalid.
- **Output to**: line.strip, line.partition, key.strip, None.strip, line.startswith

### prellm.trace._format_tree_value
> Format a value for display in the decision tree — no truncation.
- **Output to**: isinstance, str, isinstance, json.dumps, val.replace

### prellm._get_process_chain

### prellm.extractors.format_classification_context
> Extract and format classification context from preprocessing result.
- **Output to**: state.get, isinstance, state.get, classification.get, classification.get

### prellm.extractors.format_context_schema
> Extract and format context schema information.
- **Output to**: extra_context.get, schema_data.get, schema_data.get, schema_data.get, isinstance

### prellm.extractors.format_runtime_context
> Extract and format runtime context information.
- **Output to**: extra_context.get, runtime.get, runtime.get, sys_info.get, sys_info.get

### prellm.extractors.format_user_context
> Extract and format user context information.
- **Output to**: extra_context.get, parts.append

### prellm.pipeline_ops.run_preprocessing
> Run the small-LLM preprocessing step. Returns (prep_result, duration_ms).
- **Output to**: time.time, preprocessor.preprocess, time.time

### prellm.prompt_registry.PromptRegistry.validate
> Validate that all prompts have non-empty templates. Returns list of error messages.
- **Output to**: self._ensure_loaded, set, self._entries.items, self._entries.keys, errors.append

### prellm.cli_query._execute_and_format_result
> Execute the query and format output.
- **Output to**: asyncio.run, prellm.core.preprocess_and_execute, recorder.stop, typer.echo, recorder.save

### prellm.validators.ResponseValidator.validate
> Validate a dict against a named schema.

Args:
    data: The data dict to validate (typically parsed
- **Output to**: self._ensure_loaded, self._schemas.get, schema.types.items, schema.constraints.items, ValidationResult

### prellm.validators.ResponseValidator.validate_or_retry
> Validate, and if invalid, call retry_fn and try again.

Args:
    data: Initial data to validate.
  
- **Output to**: self.validate, logger.info, retry_fn, self.validate

### prellm.core._trace_preprocess_configuration
- **Output to**: trace.step, str

### prellm.core.preprocess_and_execute
> One function to preprocess and execute — like litellm.completion() but with small LLM decomposition.
- **Output to**: prellm.core._resolve_pipeline_name, prellm.core._apply_config_overrides, logger.info, prellm.trace.get_current_trace, prellm.core._trace_preprocess_configuration

### prellm.core.preprocess_and_execute_sync
> Synchronous version of preprocess_and_execute() — runs the async function in an event loop.

Usage:

- **Output to**: asyncio.run, prellm.core.preprocess_and_execute

### prellm.llm_provider.LLMProvider._parse_json
> Best-effort JSON extraction from LLM output.
- **Output to**: text.strip, logger.warning, json.loads, text.split, text.find

### prellm.cli_commands.process
> Execute a DevOps process chain.
- **Output to**: typer.Argument, typer.Option, typer.Option, typer.Option, typer.Option

### prellm.pipeline.PromptPipeline._algo_yaml_formatter
> Format pipeline state into structured executor input.
- **Output to**: inputs.get, state.get, state.get, isinstance, str

### prellm.server._parse_model_pair
> Parse 'prellm:qwen→claude' or 'prellm:small→large' into (small, large) model strings.

Special cases
- **Output to**: model_str.split, None.lower, pair.split, len, pair.split

### prellm.server.batch_process
> Process multiple queries in parallel.
- **Output to**: app.post, HTTPException, asyncio.gather, list, prellm.core.preprocess_and_execute

### analysis.collector._parse_map_stats_line
> Parse: # stats: 814 func | 0 cls | 108 mod | CC̄=4.6
- **Output to**: line.split, part.strip, re.search, re.search, re.search

### analysis.collector._parse_map_alerts_line
> Parse: # alerts[5]: CC _extract=65; fan-out _extract=45
- **Output to**: re.finditer, re.finditer, max, max, int

## Public API Surface

Functions exposed as public API (no underscore prefix):

- `cli.app.plan_all` - 57 calls
- `prellm.cli_context.context` - 49 calls
- `orchestration.instances.manager.InstanceManager.load_instances` - 43 calls
- `cli.app.plan_monitor` - 43 calls
- `tools.vscode_manager.VSCodeManager.print_quick_start` - 36 calls
- `orchestration.vscode.orchestrator.VSCodeOrchestrator.load_config` - 36 calls
- `orchestration.ratelimit.limiter.RateLimiter.load_limits` - 36 calls
- `planfile.generate_strategy.main` - 35 calls
- `orchestration.session.manager.SessionManager.load_sessions` - 34 calls
- `orchestration.queue.manager.QueueManager.load_queues` - 34 calls
- `cli.app.plan_models` - 34 calls
- `tools.ai_tools_manager.AIToolsManager.print_usage_examples` - 31 calls
- `tools.health_checker.HealthChecker.monitor_services` - 30 calls
- `orchestration.llm.orchestrator.LLMOrchestrator.load_config` - 30 calls
- `orchestration.queue.manager.QueueManager.print_status_summary` - 30 calls
- `prellm.cli_commands.decompose` - 29 calls
- `orchestration.ratelimit.limiter.RateLimiter.print_status_summary` - 29 calls
- `cli.app.plan_detect` - 28 calls
- `prellm.env_config.get_env_config` - 27 calls
- `prellm.pipeline_ops.execute_v3_pipeline` - 27 calls
- `tools.docker_manager.DockerManager.print_status_summary` - 27 calls
- `cli.app.plan_wizard` - 27 calls
- `orchestration.session.manager.SessionManager.print_status_summary` - 26 calls
- `prellm.cli_config.config_show_cmd` - 25 calls
- `prellm.cli_commands.budget` - 25 calls
- `orchestration.vscode.orchestrator.VSCodeOrchestrator.print_status_summary` - 25 calls
- `tools.vscode_manager.VSCodeManager.install_extensions` - 24 calls
- `config.LlxConfig.load` - 23 calls
- `tools.config_manager.ConfigManager.restore_configs` - 23 calls
- `planfile.runner.run_strategy` - 23 calls
- `orchestration.instances.manager.InstanceManager.print_status_summary` - 23 calls
- `orchestration.vscode.orchestrator.VSCodeOrchestrator.start_instance` - 23 calls
- `prellm.pipeline.PromptPipeline.from_yaml` - 22 calls
- `prellm.server.chat_completions` - 22 calls
- `cli.app.plan_run` - 22 calls
- `litellm_config.LiteLLMConfig.load` - 21 calls
- `prellm.cli_commands.serve` - 21 calls
- `tools.ai_tools_manager.AIToolsManager.access_shell` - 21 calls
- `tools.ai_tools_manager.AIToolsManager.print_status_summary` - 21 calls
- `tools.config_manager.ConfigManager.backup_configs` - 21 calls

## System Interactions

How components interact:

```mermaid
graph TD
```

## Reverse Engineering Guidelines

1. **Entry Points**: Start analysis from the entry points listed above
2. **Core Logic**: Focus on classes with many methods
3. **Data Flow**: Follow data transformation functions
4. **Process Flows**: Use the flow diagrams for execution paths
5. **API Surface**: Public API functions reveal the interface

## Context for LLM

Maintain the identified architectural patterns and public API surface when suggesting changes.