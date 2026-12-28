# CLAUDE.md — AI Painting Tutor

## 1. Project overview

**AI Painting Tutor** is an AI-powered application that teaches users how to reproduce an existing painting on a real canvas.

The user uploads a reference artwork. The application analyzes it, reconstructs a plausible painting progression, and generates an illustrated step-by-step tutorial adapted to the user's painting level and available materials.

The goal is to act as a personal virtual painting teacher, not simply an image analysis or art generation tool.

### Product positioning

- Physical painting, not digital painting.
- Acrylic painting only for v1.
- Beginner and intermediate painters.
- Initial audience: project owner and a small community of painters.
- Simple, accessible and visually engaging learning experience.
- Focus on practical instructions that users can follow while painting.

The product should help users understand:
- What to paint first.
- Which area to work on.
- Which brush to use.
- Which colors to mix.
- Which technique to apply.
- How to achieve the expected result.

## 2. Product scope — MVP v1

The first version must support the following journey:

1. Upload a reference painting.
2. Select painting level.
3. Select available acrylic paints.
4. Select available brushes.
5. Enter canvas dimensions.
6. Analyze the reference artwork.
7. Reconstruct plausible intermediate painting stages.
8. Generate a structured illustrated tutorial.
9. Navigate through the steps.
10. Save the course and local progress.

### Explicitly out of scope for v1

- Oil, watercolor and gouache.
- Video tutorials.
- Social network or community features.
- Marketplace.
- Complex user authentication.
- Automatic recognition of physical painting materials.
- Mandatory photographs of the user's materials.
- Model training or fine-tuning.
- Kubernetes or complex cloud infrastructure.
- Multi-agent orchestration.

Prioritize a working end-to-end experience over feature quantity.

## 3. Core differentiator

The key differentiator is the combination of:

1. Visual reconstruction of a plausible painting process.
2. Pedagogical instructions adapted to the user.
3. Practical acrylic paint mixing recommendations based on the user's actual pigments.

The application should not merely describe an artwork. It should teach someone how to reproduce it physically.

## 4. Inverse Painting integration

Official project:

https://github.com/ArmastusChen/inverse_painting

Official project website:

https://inversepainting.github.io/

Inverse Painting is an existing pretrained research model that reconstructs plausible intermediate stages from a finished painting.

**Important: do not recreate or retrain this model.**

Its role is to provide:
- Intermediate painting images.
- Plausible painting progression.
- Spatial information and masks when available.
- A visual foundation for the tutorial.

It does NOT provide:
- Reliable historical painting steps.
- Exact physical brush movements.
- Exact pigment mixing recipes.
- Beginner-friendly instructions.
- Guaranteed correct artistic decisions.

Never describe reconstructed stages as the actual historical process used by the original artist.

### Inference infrastructure

Inverse Painting must run exclusively on a remote RunPod GPU instance.

Local development machine:
- Linux.
- 32 GB RAM.
- Intel integrated GPU.
- No NVIDIA GPU.
- No CUDA.
- No local model inference.

RunPod:
- NVIDIA GPU.
- CUDA-compatible environment.
- PyTorch and model dependencies.
- Inverse Painting repository.
- Pretrained checkpoints.

The model checkpoints have already been downloaded locally. Their transfer to the persistent RunPod volume and successful inference still need to be verified.

### Integration architecture

Create an independent InversePaintingClient in the local application.

The preferred integration is an HTTP API exposed by a lightweight inference service running on RunPod.

Expected workflow:
1. Submit artwork image.
2. Receive inference job ID.
3. Poll job status.
4. Retrieve generated intermediate images and masks.
5. Return structured results to the local application.

Use asynchronous jobs to avoid long HTTP requests.

Implement:
- Request and response schemas.
- Authentication.
- Timeouts.
- Retries.
- Error handling.
- Job status tracking.
- Result retrieval.

Keep the integration independent of the frontend and course generation logic.

If RunPod is unavailable, provide a mock inference provider so development can continue.

Do not deploy a GPU instance, incur cloud costs or modify RunPod resources without approval.

## 5. Technology stack

Preferred stack:

### Local application
- Python 3.10+
- FastAPI backend.
- Streamlit frontend for MVP.
- Pydantic for schemas and validation.
- Pytest.
- Docker where useful.

### AI services
- Interchangeable multimodal LLM provider: Claude or OpenAI.
- Image generation API for missing illustrative stages when necessary.
- Inverse Painting on RunPod for visual reconstruction.

### Persistence
- Local persistence for initial MVP.
- Supabase PostgreSQL and Storage integration kept optional.
- No mandatory authentication for v1.

### Architecture principles

- Modular monolith.
- Clear separation between frontend, API, services and data.
- No unnecessary microservices.
- No multi-agent framework.
- No hardcoded API keys.
- Configuration through environment variables.
- Strong typing and Pydantic validation.
- External AI services must be replaceable.
- Keep local development independent from GPU infrastructure.

## 6. Artwork analysis

The multimodal vision service analyzes the uploaded reference artwork.

Expected structured output:
- Subject.
- Composition.
- Main visual elements.
- Foreground.
- Middle ground.
- Background.
- Dominant colors.
- Lighting.
- Shadows.
- Color relationships.
- Estimated difficulty.
- Likely acrylic techniques.
- Suggested painting order.
- Important details.

Distinguish observable visual facts from uncertain interpretations.

## 7. Acrylic paint palette UX

The materials questionnaire must be extremely quick.

### Default palette

Preselect these five paints automatically:

1. Primary yellow.
2. Primary red.
3. Primary blue.
4. Titanium white.
5. Black.

The user must be able to continue without modifying the default selection.

### Optional additional paints

Display a list of selectable paint swatches:

- Orange.
- Green.
- Violet.
- Burnt Sienna.
- Yellow Ochre.
- Burnt Umber.
- Pink.
- Turquoise.
- Ultramarine Blue.
- Emerald Green.

The user can select multiple additional colors with one click.

### UX requirements

- Visual color swatches.
- Clear color names.
- Selected colors immediately visible.
- No mandatory text input.
- No photograph of materials.
- Default palette already selected.
- Optional customization should take less than 15 seconds.
- Allow the palette to be edited later.

### Important domain distinction

Separate:
- Actual pigments available in the user's paint collection.
- Colors that can be created through pigment mixing.

For example, orange can be created using red and yellow. It must not be assumed that the user owns an orange paint tube.

Store stable pigment IDs rather than relying only on display names.

HEX/RGB values are for UI display only. They are NOT physical mixing formulas.

Do not assume that all paints called primary yellow, primary red or primary blue have identical pigment properties.

## 8. Color mixing engine

This is a core business feature.

Build a deterministic and configurable pigment knowledge base.

Each pigment should include:
- Stable ID.
- Display name.
- Pigment identity or family.
- Opacity/transparency.
- Temperature.
- Relevant mixing properties.
- Available default status.

The engine must:
- Suggest plausible pigment combinations.
- Provide approximate proportions.
- Explain how to lighten or darken mixtures.
- Explain warm/cool adjustments.
- Explain how to reduce saturation.
- Adapt recipes to the user's selected palette.
- Identify colors that cannot be reproduced reliably with the available pigments.

Do not let the LLM freely invent physical pigment recipes.

Use documented pigment properties and approximate recipes.

Always communicate uncertainty and recommend test swatches when appropriate.

## 9. Course generation

Generate 8 to 15 illustrated steps, depending on how detailed the artwork is.

Each step must contain:

- Step number.
- Title.
- Canvas illustration.
- Objective.
- Area to paint.
- Recommended brush.
- Paint mixture.
- Approximate proportions.
- Technique.
- Instructions adapted to the user's level.
- Expected result.
- Drying advice.
- Common mistakes to avoid.

Typical progression:

1. Canvas preparation and composition.
2. Background.
3. Large color masses.
4. Main shapes.
5. Shadows and volumes.
6. Mid-level details.
7. Foreground.
8. Fine details.
9. Final adjustments.

Adapt the number and order of steps to the actual artwork.

Do not generate generic instructions that could apply to any painting.

Maintain visual consistency between successive stages.

Prefer reconstructed images from Inverse Painting. Use image generation only when necessary to fill missing or unsuitable stages.

Do not automatically generate 12 independent images if existing reconstructed images are usable.

## 10. Brush and technique knowledge base

Initial brushes:
- Flat brush.
- Round brush.
- Detail brush.
- Filbert brush.
- Fan brush.

The knowledge base should describe:
- Brush shape and purpose.
- Appropriate painting techniques.
- Suitable areas of an artwork.
- Beginner-friendly usage instructions.

Recommend only brushes selected by the user.

## 11. UI and visual identity

The interface should feel artistic, elegant, calm and accessible.

Visual direction:
- Warm cream background.
- Olive green accents.
- Dark charcoal typography.
- Editorial layouts.
- Large artwork previews.
- Clear step cards.
- Beautiful color swatches.
- Simple navigation.

Avoid:
- Generic SaaS dashboard aesthetics.
- Excessive gradients.
- Crowded interfaces.
- Technical jargon in user-facing content.

Main screens:
1. Home and artwork upload.
2. Materials questionnaire.
3. Artwork analysis.
4. Painting course.
5. Individual painting step.

The course view should display:
- Original artwork.
- Current intermediate stage.
- Instructions.
- Color mixture.
- Brush recommendation.
- Previous/next navigation.

## 12. Suggested project structure

```
ai-painting-tutor/
├── CLAUDE.md
├── frontend/
│   └── app.py
├── backend/
│   ├── main.py
│   ├── api/
│   │   ├── artwork.py
│   │   └── courses.py
│   ├── schemas/
│   │   ├── artwork.py
│   │   ├── materials.py
│   │   └── course.py
│   └── services/
│       ├── vision_analyzer.py
│       ├── inverse_painting.py
│       ├── color_engine.py
│       ├── course_generator.py
│       └── progress_manager.py
├── knowledge/
│   ├── acrylic_pigments.json
│   ├── brush_techniques.json
│   └── acrylic_methods.json
├── prompts/
│   ├── artwork_analysis.md
│   └── course_generation.md
├── tests/
├── .env.example
├── docker-compose.yml
└── README.md
```

Adapt the structure when justified. Avoid unnecessary files and abstractions.

## 13. Development priorities

Work incrementally.

### Priority 1: Working end-to-end prototype

- Create the project foundation.
- Implement artwork upload.
- Implement materials questionnaire.
- Implement multimodal artwork analysis.
- Implement mock Inverse Painting adapter.
- Implement structured course generation.
- Implement illustrated step navigation.

### Priority 2: Real Inverse Painting integration

- Validate RunPod environment.
- Transfer and verify checkpoints.
- Run official inference successfully.
- Expose inference API.
- Connect local client.
- Retrieve and display reconstructed stages.

### Priority 3: Pedagogical quality

- Implement pigment knowledge base.
- Implement deterministic mixing engine.
- Improve course consistency.
- Adapt instructions to skill level.
- Test on real acrylic paintings.

### Priority 4: Persistence and deployment

- Save courses and progress.
- Optional Supabase integration.
- Document startup and deployment.

## 14. Definition of done

The MVP is functional when a user can:

1. Upload an artwork.
2. Select their level.
3. Keep the default palette or add paints.
4. Select brushes and canvas dimensions.
5. Receive an artwork analysis.
6. Receive an illustrated course with 8–15 steps.
7. See a plausible progression of the painting.
8. Follow practical instructions.
9. Understand the suggested color mixtures.
10. Navigate and save progress.

Test at least:
- One landscape.
- One seascape or sunset.
- One floral composition.

The ultimate success criterion is that a beginner can reproduce the artwork on a real canvas without constantly searching for external tutorials.

## 15. Instructions for Claude Code

Act as a senior engineer and pragmatic technical partner.

- Read this file before starting work.
- Preserve the product decisions documented here.
- Do not silently expand the scope.
- Do not introduce unnecessary infrastructure.
- Do not run local GPU inference.
- Do not train or fine-tune models.
- Do not incur cloud costs without approval.
- Do not overwrite existing checkpoints or user files.
- Ask before destructive operations, paid services or major architectural changes.
- Explain technical trade-offs clearly.
- Prefer working code over theoretical architecture.
- Write tests for important business logic.
- Update README when implementation decisions change.

When starting a new task:
1. Inspect the existing codebase.
2. Identify what is already implemented.
3. Reuse existing components.
4. Report the immediate implementation plan.
5. Execute the task without rebuilding unrelated components.

**Main objective: deliver a usable AI painting tutor, not an unnecessarily complex AI infrastructure project.**
