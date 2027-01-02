
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

tenant_id UUID REFERENCES tenants(id),
user_id UUID REFERENCES users(id),

action VARCHAR(100) NOT NULL,
resource_type VARCHAR(100),
resource_id UUID,

description TEXT,
ip_address VARCHAR(45),

created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_tenant_id
ON audit_logs(tenant_id);

CREATE INDEX idx_audit_logs_user_id
ON audit_logs(user_id);

CREATE INDEX idx_audit_logs_created_at
ON audit_logs(created_at);

CREATE INDEX idx_audit_logs_action
ON audit_logs(action);
