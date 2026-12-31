from collections import Counter, deque

from services.build_config_service import BuildConfigService


class ValidationService:
    MODULE_BACKED_NODE_TYPES = {'app', 'server', 'database', 'auth', 'cache', 'storage', 'frontend', 'export'}

    def __init__(self, build_config_service=None):
        self.build_config_service = build_config_service or BuildConfigService()

    def _issue(self, severity, code, message, node_id=None, edge_id=None, module_key=None):
        issue = {
            "severity": severity,
            "code": code,
            "message": message,
        }
        if node_id:
            issue["node_id"] = node_id
        if edge_id:
            issue["edge_id"] = edge_id
        if module_key:
            issue["module_key"] = module_key
        return issue

    def _is_blank(self, value):
        if value is None:
            return True
        if isinstance(value, str):
            return value.strip() == ''
        return False

    def validate_project_architecture(self, project, nodes, edges):
        framework_language = project.framework_language or 'python'
        framework_choice = project.framework_choice or 'flask'
        profile = self.build_config_service.get_framework_profile(framework_language, framework_choice)
        metadata = self.build_config_service.get_stub_metadata(framework_language, framework_choice)
        catalog = self.build_config_service.framework_catalog(framework_language, framework_choice)
        options = catalog.get('architecture_options', {})

        nodes = nodes or []
        edges = edges or []
        issues = []

        if not nodes:
            issues.append(self._issue(
                "error",
                "missing_nodes",
                "Architecture must contain at least one node.",
            ))

        node_ids = [node.get('id') for node in nodes if node.get('id')]
        edge_ids = [edge.get('id') for edge in edges if edge.get('id')]

        for node_id, count in Counter(node_ids).items():
            if count > 1:
                issues.append(self._issue(
                    "error",
                    "duplicate_node_id",
                    f"Node id '{node_id}' is duplicated.",
                    node_id=node_id,
                ))

        for edge_id, count in Counter(edge_ids).items():
            if count > 1:
                issues.append(self._issue(
                    "error",
                    "duplicate_edge_id",
                    f"Edge id '{edge_id}' is duplicated.",
                    edge_id=edge_id,
                ))

        node_map = {node.get('id'): node for node in nodes if node.get('id')}
        node_type_map = {}
        for node in nodes:
            node_type = ((node.get('data') or {}).get('node_type') or 'module').lower()
            node_type_map.setdefault(node_type, []).append(node)

        if not node_type_map.get('app'):
            issues.append(self._issue(
                "error",
                "missing_root_node",
                f"{profile.get('display_name', 'Framework')} architecture needs an application core node.",
            ))
        if not node_type_map.get('server'):
            issues.append(self._issue(
                "error",
                "missing_server_node",
                "Architecture needs one runtime node so the generated backend has a concrete server profile.",
            ))
        if not node_type_map.get('database'):
            issues.append(self._issue(
                "error",
                "missing_database_node",
                "Architecture needs one primary database node for scaffold generation.",
            ))
        if not node_type_map.get('endpoint'):
            issues.append(self._issue(
                "error",
                "missing_endpoint_node",
                "Architecture needs at least one business endpoint node.",
            ))
        if not node_type_map.get('frontend'):
            issues.append(self._issue(
                "warning",
                "missing_frontend_handoff",
                "No frontend handoff node is configured. Export will still work, but the pitch story is weaker.",
            ))
        if not node_type_map.get('export'):
            issues.append(self._issue(
                "warning",
                "missing_export_node",
                "No export node is configured. ZIP download still works, but the architecture is missing explicit delivery intent.",
            ))

        for singleton_type in ('app', 'server', 'database', 'auth', 'frontend', 'export'):
            if len(node_type_map.get(singleton_type, [])) > 1:
                issues.append(self._issue(
                    "warning",
                    "duplicate_singleton_type",
                    f"Multiple '{singleton_type}' nodes are configured. Only the first one will drive generation.",
                    node_id=node_type_map[singleton_type][1].get('id'),
                ))

        adjacency = {node_id: set() for node_id in node_map}
        connected_node_ids = set()

        for edge in edges:
            edge_id = edge.get('id')
            source = edge.get('source')
            target = edge.get('target')

            if not source or not target:
                issues.append(self._issue(
                    "error",
                    "incomplete_edge",
                    "Every edge must define both source and target.",
                    edge_id=edge_id,
                ))
                continue

            if source not in node_map:
                issues.append(self._issue(
                    "error",
                    "unknown_edge_source",
                    f"Edge references missing source node '{source}'.",
                    edge_id=edge_id,
                ))
                continue

            if target not in node_map:
                issues.append(self._issue(
                    "error",
                    "unknown_edge_target",
                    f"Edge references missing target node '{target}'.",
                    edge_id=edge_id,
                ))
                continue

            if source == target:
                issues.append(self._issue(
                    "error",
                    "self_loop_edge",
                    "Self-loop edges are not supported.",
                    edge_id=edge_id,
                    node_id=source,
                ))
                continue

            adjacency[source].add(target)
            adjacency[target].add(source)
            connected_node_ids.add(source)
            connected_node_ids.add(target)

        reachable_from_root = set()
        queue = deque(node.get('id') for node in node_type_map.get('app', []) if node.get('id'))
        while queue:
            current = queue.popleft()
            if current in reachable_from_root:
                continue
            reachable_from_root.add(current)
            for neighbor in adjacency.get(current, set()):
                if neighbor not in reachable_from_root:
                    queue.append(neighbor)

        build_config = self.build_config_service.build_config(project, nodes, edges)
        module_descriptors = build_config.get('module_descriptors', [])
        dynamic_nodes = build_config.get('dynamic_nodes', {})
        endpoint_descriptors = dynamic_nodes.get('endpoints', [])
        runtime_profile = dynamic_nodes.get('runtime_profile', {})
        database_profile = dynamic_nodes.get('database_profile', {})
        auth_profile = dynamic_nodes.get('auth_profile', {})

        if not module_descriptors and nodes:
            issues.append(self._issue(
                "error",
                "no_modules_resolved",
                "No framework modules were resolved from the current nodes.",
            ))

        descriptor_map = {}
        for descriptor in module_descriptors:
            descriptor_map.setdefault(descriptor['node_id'], []).append(descriptor)

        runtime_options = {item['value'] for item in options.get('runtimes', [])}
        if runtime_profile.get('runtime') not in runtime_options:
            server_nodes = node_type_map.get('server', [])
            issues.append(self._issue(
                "error",
                "invalid_runtime_choice",
                f"Runtime '{runtime_profile.get('runtime')}' is not supported for {framework_choice}.",
                node_id=server_nodes[0].get('id') if server_nodes else None,
            ))

        database_options = {item['value'] for item in options.get('database_providers', [])}
        if database_profile.get('provider') not in database_options:
            db_nodes = node_type_map.get('database', [])
            issues.append(self._issue(
                "error",
                "invalid_database_provider",
                f"Database provider '{database_profile.get('provider')}' is not supported.",
                node_id=db_nodes[0].get('id') if db_nodes else None,
            ))

        auth_options = {item['value'] for item in options.get('auth_strategies', [])}
        if auth_profile.get('strategy') not in auth_options:
            auth_nodes = node_type_map.get('auth', [])
            issues.append(self._issue(
                "error",
                "invalid_auth_strategy",
                f"Auth strategy '{auth_profile.get('strategy')}' is not supported for {framework_choice}.",
                node_id=auth_nodes[0].get('id') if auth_nodes else None,
            ))

        seen_routes = set()
        allowed_methods = {item['value'] for item in options.get('endpoint_methods', [])}
        for endpoint in endpoint_descriptors:
            route_key = (endpoint.get('method'), endpoint.get('path'))
            if endpoint.get('method') not in allowed_methods:
                issues.append(self._issue(
                    "error",
                    "invalid_endpoint_method",
                    f"Endpoint '{endpoint.get('name')}' uses unsupported method '{endpoint.get('method')}'.",
                    node_id=endpoint.get('node_id'),
                ))
            if self._is_blank(endpoint.get('name')):
                issues.append(self._issue(
                    "error",
                    "missing_endpoint_name",
                    "Endpoint nodes require a name.",
                    node_id=endpoint.get('node_id'),
                ))
            if self._is_blank(endpoint.get('description')):
                issues.append(self._issue(
                    "error",
                    "missing_endpoint_description",
                    f"Endpoint '{endpoint.get('name')}' requires a description.",
                    node_id=endpoint.get('node_id'),
                ))
            if self._is_blank(endpoint.get('path')) or not str(endpoint.get('path')).startswith('/'):
                issues.append(self._issue(
                    "error",
                    "invalid_endpoint_path",
                    f"Endpoint '{endpoint.get('name')}' must use a path starting with '/'.",
                    node_id=endpoint.get('node_id'),
                ))
            if route_key in seen_routes:
                issues.append(self._issue(
                    "error",
                    "duplicate_endpoint_route",
                    f"Route '{endpoint.get('method')} {endpoint.get('path')}' is duplicated.",
                    node_id=endpoint.get('node_id'),
                ))
            else:
                seen_routes.add(route_key)

            if endpoint.get('auth_required') and not auth_profile.get('enabled'):
                issues.append(self._issue(
                    "error",
                    "endpoint_requires_auth_without_auth_node",
                    f"Endpoint '{endpoint.get('name')}' requires auth, but no auth strategy is enabled.",
                    node_id=endpoint.get('node_id'),
                ))

        for node in nodes:
            node_id = node.get('id')
            node_data = node.get('data') or {}
            node_type = str(node_data.get('node_type') or 'module').lower()
            resolved_module_keys = self.build_config_service._coerce_module_keys(
                node,
                framework_language,
                framework_choice,
            )

            if node_type in self.MODULE_BACKED_NODE_TYPES and not resolved_module_keys:
                issues.append(self._issue(
                    "warning",
                    "node_without_modules",
                    f"Node '{node_data.get('label', node_id)}' does not map to any known modules.",
                    node_id=node_id,
                ))

            if node_id not in connected_node_ids and len(nodes) > 1:
                issues.append(self._issue(
                    "warning",
                    "disconnected_node",
                    f"Node '{node_data.get('label', node_id)}' is disconnected from the architecture graph.",
                    node_id=node_id,
                ))

            if reachable_from_root and node_id not in reachable_from_root:
                issues.append(self._issue(
                    "warning",
                    "unreachable_node",
                    f"Node '{node_data.get('label', node_id)}' is not connected to the application core node.",
                    node_id=node_id,
                ))

            for descriptor in descriptor_map.get(node_id, []):
                module_key = descriptor.get('module_key')
                module_info = metadata.get(module_key, {})
                schema = module_info.get('config_schema', {})
                schema_properties = schema.get('properties', {})
                required_fields = schema.get('required', [])
                values = descriptor.get('values', {})

                for field_name in required_fields:
                    if self._is_blank(values.get(field_name)):
                        issues.append(self._issue(
                            "error",
                            "missing_required_value",
                            f"Module '{module_key}' requires '{field_name}'.",
                            node_id=node_id,
                            module_key=module_key,
                        ))

                if module_info.get('category') == 'database' and (
                    'DATABASE_URL' in schema_properties or 'DATABASE_URL' in values
                ):
                    database_url = values.get('DATABASE_URL')
                    if self._is_blank(database_url):
                        issues.append(self._issue(
                            "error",
                            "missing_database_url",
                            f"Database module '{module_key}' requires a DATABASE_URL value.",
                            node_id=node_id,
                            module_key=module_key,
                        ))

        severities = Counter(issue['severity'] for issue in issues)
        issues.sort(key=lambda issue: (0 if issue['severity'] == 'error' else 1, issue['code']))

        return {
            "is_valid": severities.get('error', 0) == 0,
            "summary": {
                "errors": severities.get('error', 0),
                "warnings": severities.get('warning', 0),
                "nodes": len(nodes),
                "edges": len(edges),
                "modules": len(module_descriptors),
                "endpoints": len(endpoint_descriptors),
            },
            "issues": issues,
        }
