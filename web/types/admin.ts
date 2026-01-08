export interface ManualEvent {
  id: string;
  eventType: string;
  title: string;
  startTime: Date;
  endTime: Date;
  wilayaId?: number | null;
  keywords: string[];
  priority: number;
  createdBy: string;
  createdAt: Date;
  updatedAt: Date;
}

export interface CreateManualEventInput {
  eventType: string;
  title: string;
  startTime: Date;
  endTime: Date;
  wilayaId?: number;
  keywords: string[];
  priority?: number;
}

export interface PipelineRun {
  id: string;
  pipelineName: string;
  startTime: Date;
  endTime?: Date | null;
  status: 'running' | 'success' | 'failed';
  rowsIn: number;
  rowsOut: number;
  dqPassed?: boolean | null;
  dqReportPath?: string | null;
  logs?: string | null;
  createdAt: Date;
}

export interface ModerationAction {
  id: string;
  contentType: string;
  contentId: string;
  action: string;
  reason?: string | null;
  moderatorId: string;
  createdAt: Date;
}

export interface PlatformStats {
  totalUsers: number;
  totalPosts: number;
  totalComments: number;
  activeUsers: number;
  totalViews: number;
  totalUpvotes: number;
}
