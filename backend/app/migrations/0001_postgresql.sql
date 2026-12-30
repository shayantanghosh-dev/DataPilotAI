CREATE TABLE IF NOT EXISTS datasets (
	id SERIAL NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	original_filename VARCHAR(255) NOT NULL, 
	storage_path VARCHAR(1024) NOT NULL, 
	file_type VARCHAR(20) NOT NULL, 
	file_size BIGINT NOT NULL, 
	row_count BIGINT NOT NULL, 
	column_count INTEGER NOT NULL, 
	schema_info JSONB NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS workspace_accounts (
	username VARCHAR(32) NOT NULL, 
	password_hash VARCHAR(150) NOT NULL, 
	PRIMARY KEY (username)
);

CREATE TABLE IF NOT EXISTS workspace_sessions (
	token_hash VARCHAR(64) NOT NULL, 
	username VARCHAR(32) NOT NULL, 
	expires_at BIGINT NOT NULL, 
	PRIMARY KEY (token_hash)
);

CREATE INDEX IF NOT EXISTS ix_workspace_sessions_expires_at ON workspace_sessions (expires_at);

CREATE INDEX IF NOT EXISTS ix_workspace_sessions_username ON workspace_sessions (username);

CREATE TABLE IF NOT EXISTS conversations (
	id SERIAL NOT NULL, 
	dataset_id INTEGER NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(dataset_id) REFERENCES datasets (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_conversations_dataset_id ON conversations (dataset_id);

CREATE TABLE IF NOT EXISTS dataset_ownership (
	dataset_id INTEGER NOT NULL, 
	username VARCHAR(32) NOT NULL, 
	PRIMARY KEY (dataset_id), 
	FOREIGN KEY(dataset_id) REFERENCES datasets (id) ON DELETE CASCADE, 
	FOREIGN KEY(username) REFERENCES workspace_accounts (username) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_dataset_ownership_username ON dataset_ownership (username);

CREATE TABLE IF NOT EXISTS reports (
	id SERIAL NOT NULL, 
	dataset_id INTEGER NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	report_type VARCHAR(50) NOT NULL, 
	summary TEXT, 
	file_path VARCHAR(1024), 
	status VARCHAR(30) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(dataset_id) REFERENCES datasets (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_reports_dataset_id ON reports (dataset_id);

CREATE TABLE IF NOT EXISTS messages (
	id SERIAL NOT NULL, 
	conversation_id INTEGER NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	content TEXT NOT NULL, 
	extra_data JSONB NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_message_role CHECK (role IN ('user', 'assistant', 'system')), 
	FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_messages_conversation_id ON messages (conversation_id);

CREATE TABLE IF NOT EXISTS query_history (
	id SERIAL NOT NULL, 
	dataset_id INTEGER NOT NULL, 
	conversation_id INTEGER, 
	user_question TEXT NOT NULL, 
	generated_sql TEXT NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	execution_ms FLOAT, 
	result_row_count INTEGER, 
	error_message TEXT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(dataset_id) REFERENCES datasets (id) ON DELETE CASCADE, 
	FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_query_history_conversation_id ON query_history (conversation_id);

CREATE INDEX IF NOT EXISTS ix_query_history_dataset_id ON query_history (dataset_id);
