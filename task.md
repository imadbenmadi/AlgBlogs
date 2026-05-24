Semester Task for Grading
Dear Students,
 
Throughout the semester you will be required to create a grading task where you'll design and deploy a cloud-native solution for an application of your choice. The solution must demonstrate the full cycle of infrastructure provisioning, application deployment, and continuous integration/continuous deployment (CI/CD) using cloud technologies and Infrastructure as Code (IaC).
 
Task Breakdown:
Choose an Application
You are free to use any application you already have or find, as long as it has at least a web frontend and a backend database. This is intentionally open-ended — bring your own project, use an open-source app, or pick anything that fits the criteria.
If you don't have a project at hand, here are some sample applications you can use as a starting point: eShopOnWeb, Pet Store Sample App, Online Boutique, Sock Shop
Clone the repository to your local environment and analyze the application's architecture (frontend, backend, database, etc.) and its deployment needs.
Provision Cloud Infrastructure Using IaC
Design and implement a cloud environment for your selected application using Infrastructure as Code (e.g., Terraform, OpenTofu, or any cloud-native IaC tool such as AWS CloudFormation, Azure Bicep, or Pulumi).
Your IaC script must provision the full infrastructure in a single command (e.g., terraform apply).
You are free to deploy the application in one of the following formats:
VM: A virtual machine running the application.
PaaS: Platform-as-a-Service (e.g., Azure App Service, Google App Engine).
Kubernetes: Using managed Kubernetes (e.g., Azure AKS, AWS EKS, Google GKE) or a self-managed Kubernetes cluster.
The backend database can be deployed in any form:
Running in a VM (although this is not recommended).
DBaaS: Database as a Service (e.g., Azure SQL, AWS RDS).
Kubernetes Pod: Managed within the same Kubernetes cluster as the application.
Implement a CI/CD Pipeline
Create a CI/CD pipeline for the GitHub repository using any automation tool such as GitHub Actions, GitLab CI, CircleCI, or Azure Pipelines.
The pipeline must automatically trigger on code changes pushed to the repository.
The pipeline must include steps to build, test (if tests exist), and deploy the updated application to your cloud environment — meaning any code change merged to the main branch should result in a new version of the app being automatically deployed without any manual steps.
The goal is a fully automated flow: code change in Git → build → deploy to cloud.
Cloud Platform
Default Platform: You can use your Azure subscription to implement this task.
Alternative Cloud: If you choose to implement the task using a different cloud platform (AWS, GCP, etc.), you will automatically earn an "A" grade for the task.
Deliverables:
Cloud Infrastructure Documentation:
Provide documentation of the IaC you implemented, explaining the key components of your cloud infrastructure.
Justify your choice of deployment platform (VM, PaaS, or Kubernetes) and the database solution (DBaaS, Kubernetes pod, etc.).
CI/CD Pipeline Documentation:
Document the steps and tools used to implement your CI/CD pipeline.
Explain how the pipeline ensures that code changes are automatically built and deployed to your cloud environment.
Demo:
At the end of the semester, you will give a live demo showcasing:
The working application running in your cloud environment.
How your IaC script provisions the environment in one command.
The CI/CD pipeline in action — demonstrating a code change being automatically built and deployed.
You must be able to explain and defend your design choices for both the cloud infrastructure and CI/CD setup.
Grading Criteria:
Cloud Infrastructure (40%):
Quality and completeness of the IaC implementation.
Suitability of the chosen cloud services and database solution.
Justification of design choices.
CI/CD Pipeline (20%):
Correct and complete implementation of the automated build and deploy pipeline.
Pipeline triggers reliably on code changes and deploys without manual intervention.
Demo and Explanation (40%):
Successful demonstration of the application running in the cloud.
Clarity and thoroughness in explaining the deployment and pipeline.
Ability to justify the decisions made and how they align with cloud-native principles.
Bonus:
Cross-cloud deployment: If you implement the entire solution on a cloud platform other than Azure, you will receive one grade better for successfully demonstrating cross-platform skills.
Notes:
Collaboration: You can discuss general cloud-native concepts with peers, but the task and implementation must be your own work.
Deadline: May 22th.
Consultancy: If you need a dedicated consultancy timeslot, please don't hesitate to contact us.
Good luck, and happy coding!
 