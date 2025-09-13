# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Development Commands

### Setup and Installation
```bash
# Use specific Node version
nvm use

# Install dependencies
npm install

# Clean install if needed
npm run clean-start
```

### Development Workflow
```bash
# Start development server (Vite dev server on port 3000)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Testing and Validation
```bash
# TypeScript type checking
npm run check:ts

# Physics collision sanity test
npm run test:physics

# Autopilot functionality test
npm run test:ap

# List unused dependencies
npm run list:unused
```

### Single File Testing
```bash
# Run specific test file
node --import tsx tools/tests/autopilot.test.ts

# Run physics collision check
node tools/collision-check.mjs
```

## Architecture Overview

### High-Level Structure
This is a **Three.js + React spacecraft simulator** with physics-backed dynamics and modular autopilot systems. The application combines:
- **Core 3D Engine**: Three.js with Rapier physics (WASM)
- **UI Layer**: React-based cockpit interface
- **Physics Simulation**: Rigid-body dynamics with zero gravity
- **Autopilot System**: Modular PID-controlled autopilot modes
- **Real-time Rendering**: Vite-powered development with post-processing

### Key Architectural Components

#### Core System (`src/core/`)
- **BasicWorld**: Main world controller, manages scene, physics, spacecraft lifecycle
- **Spacecraft**: Individual spacecraft entities with physics bodies and RCS thrusters  
- **WorldRenderer**: Three.js rendering pipeline with post-processing effects

#### Controllers (`src/controllers/`)
- **SpacecraftController**: Handles manual controls, thruster allocation, autopilot coordination
- **Autopilot**: Multi-mode autopilot system with PID controllers
- **DockingController**: Automated docking system between spacecraft

#### Physics Integration (`src/physics/`)
- **Rapier Physics**: WASM-based rigid body physics engine
- **Engine Abstraction**: Unified interface for physics operations

#### UI Components (`src/components/`)
- **Cockpit**: Main React UI container with draggable windows
- **Windows**: Specialized UI panels (Telemetry, Autopilot, PID tuning, Cameras, etc.)
- **Draggable System**: Window management for cockpit interface

### Data Flow Patterns

#### Input Handling
1. **Keyboard Events**: App.tsx → BasicWorld → SpacecraftController → Manual/Autopilot modes
2. **UI Interactions**: React components → Spacecraft/Controller state → Physics updates

#### Autopilot Architecture
- **Mode-based System**: Each autopilot mode (orientation match, go-to-position, etc.) is a separate class
- **PID Control**: Multiple PID controllers for different control domains (orientation, position, momentum)
- **Worker Integration**: Compute-heavy autopilot calculations can run in web workers
- **Thruster Allocation**: Vector-based thruster force distribution using ManualAllocator

#### Physics Integration
- **Update Loop**: BasicWorld manages 60fps render loop with physics stepping
- **State Synchronization**: Physics bodies sync with Three.js visual objects
- **Collision Detection**: Used for docking detection and proximity operations

### Configuration System

#### Path Aliases (vite.config.ts)
- `@/*` → `src/*`
- `@components` → `src/components`  
- `@controllers` → `src/controllers`
- `@core` → `src/core`
- `@scenes` → `src/scenes`
- Plus other domain-specific aliases

#### TypeScript Configuration
- **Strict Mode**: Full TypeScript strictness enabled
- **Module Resolution**: ESNext with bundler mode for Vite
- **React JSX**: Modern react-jsx transform
- **Path Mapping**: Matches Vite aliases for consistent imports

### Performance Considerations

#### Bundle Optimization
- **Manual Chunks**: Vendor libraries (Three.js), scenes, controllers split into separate chunks
- **Large Asset Handling**: WASM files (Rapier physics) handled with increased warning thresholds
- **Asset Types**: EXR, TIFF, standard image formats supported

#### Runtime Performance
- **60fps Target**: Fixed timestep physics with requestAnimationFrame
- **Object Pooling**: Reusable buffers for force calculations and vector operations
- **Conditional Updates**: Helper arrows and visual effects only update when visible
- **Lazy Workers**: Autopilot web workers only created when modes are enabled

### Key Integrations

#### State Management
- Global state store for UI preferences (camera mode, grid visibility)
- Per-spacecraft state managed locally in controllers
- React state for UI component coordination

#### Docking System
- **Passive Auto-Docking**: Automatic docking when spacecraft come within thresholds
- **Multi-Port Support**: Front/back docking ports per spacecraft
- **Cluster Coordination**: Docked spacecraft operate as unified systems

#### Camera System
- **Multiple Modes**: Follow mode, free camera, orbital controls
- **Docking Cameras**: Per-port cameras for precision docking operations
- **Smooth Transitions**: Interpolated camera movements between targets

## Development Guidelines

### Adding New Autopilot Modes
1. Create class in `src/controllers/autopilot/` extending AutopilotMode interface
2. Integrate into main Autopilot class constructor and mode switching
3. Add UI controls in AutopilotWindow.tsx
4. Consider PID controller requirements and thruster group allocation

### Physics Integration
- Always sync Three.js objects with physics bodies in update loops
- Use world transforms for cross-spacecraft calculations  
- Physics bodies are the source of truth for position/rotation
- Handle cleanup properly to avoid memory leaks

### UI Component Patterns  
- Windows use DraggableWindow wrapper for consistent behavior
- State changes should flow up to parent components
- Use specialized UI components (NumberInput, RangeInput) for consistent styling
- Keyboard shortcuts handled at App level, not individual components

### Code Organization
- Use path aliases consistently - prefer `@/core/BasicWorld` over relative paths
- Group related functionality in directories (autopilot/, docking/, etc.)
- Keep configuration separate from implementation
- Logger usage: `createLogger('domain:ClassName')` pattern

### Testing Strategy
- Physics sanity checks with collision-check.mjs
- Autopilot functionality testing with dedicated test files  
- TypeScript validation with `npm run check:ts`
- No complex unit testing framework - focused integration testing
