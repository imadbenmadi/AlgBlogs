# AlgBlogs Shared Code

Shared TypeScript types, utilities, and data used across the AlgBlogs frontend applications.

## Structure

```
shared/
├── types/          # TypeScript type definitions matching API schemas
├── utils/          # Shared utilities (API client, date formatting, etc.)
├── data/           # Static data (Wilayas, constants)
└── README.md
```

## Usage

### Types

```typescript
import type { FeedResponse, TrendResponse, Wilaya } from '@algblogs/shared/types';
```

### Wilaya Data

```typescript
import { WILAYAS, getWilayaById, isValidWilayaId } from '@algblogs/shared/data';

// Get all wilayas
console.log(WILAYAS);

// Get specific wilaya
const algiers = getWilayaById(16);

// Validate wilaya ID
if (isValidWilayaId(wilayaId)) {
  // Valid
}
```

### API Client

```typescript
import { apiClient } from '@algblogs/shared/utils';

// GET request
const feed = await apiClient.get('/feed', { user_id: '123', limit: 20 });

// POST request
const event = await apiClient.post('/admin/events', eventData);
```

### Date Utilities

```typescript
import { formatRelativeTime, formatDate, formatDateTime } from '@algblogs/shared/utils';

formatRelativeTime('2024-01-01T10:00:00Z'); // "2 hours ago"
formatDate('2024-01-01T10:00:00Z'); // "Jan 1, 2024"
formatDateTime('2024-01-01T10:00:00Z'); // "Jan 1, 2024 at 10:00 AM"
```

## Features

- **Type Safety**: All API schemas as TypeScript types
- **Wilaya Data**: Complete list of 58 Algerian wilayas with Arabic names
- **API Client**: Consistent API request handling with error management
- **Date Utilities**: Common date formatting functions
- **Reusable**: Used by both user website and admin dashboard
