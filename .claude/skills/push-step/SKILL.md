---
name: push-step
description: Test, commit and push the finished step
disable-model-invocation: true
---
1. Use the run-tests skill. If any test fails, stop and tell me.
2. Show git status. Make sure .env and *.db are not included.
3. Commit with a short message about this step.
4. Push to origin.