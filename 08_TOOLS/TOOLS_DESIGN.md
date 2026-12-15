\# SUNNY — COMPUTER TOOLS



\## 1. Purpose



Sunny should be able to interact with the computer through a controlled tool system.



\## 2. Initial capabilities



Sunny should eventually be able to:



\- Open applications.

\- Open folders and files.

\- Search for files.

\- Read supported documents.

\- Create new files.

\- Organize files and folders.

\- Execute approved commands.

\- Provide information about the computer.



\## 3. Permission system



Every tool must have defined permissions.



\### Level 1 — Safe actions



Actions that can be performed without additional confirmation:

\- Opening applications.

\- Showing information.

\- Searching for files.

\- Reading permitted documents.



\### Level 2 — Confirmation required



Sunny must ask before:

\- Creating or modifying files.

\- Moving files.

\- Installing software.

\- Running system commands.



\### Level 3 — Restricted actions



Sunny must never perform these actions autonomously:

\- Deleting important files.

\- Changing security settings.

\- Accessing passwords or credentials.

\- Sending private information externally.

\- Making irreversible system changes.



\## 4. Tool architecture



Each tool must have:

\- A clear purpose.

\- Defined input parameters.

\- Defined permissions.

\- Error handling.

\- An execution result.



\## 5. Main principle



Sunny should assist with computer operations while keeping the user in control.



No action should exceed the permissions granted by the user.

