---
module: "DevOps"
topic: "Platform Engineering and FinOps"
subtopic: "Notes"
status: unread
---
```
DevOps Learning Curriculum — Notes Overview
├── DevOps Foundations
│   ├── What is DevOps: culture + collaboration + automation
│   ├── Career alignment: T-shaped skills, automation mindset
│   └── Core terms: infrastructure, scaling, monitoring, automation
├── Prerequisites
│   ├── Python / Shell scripting: automation, data processing
│   ├── Networking: TCP/IP, DNS, HTTP/S, load balancing, firewalls
│   └── Cloud: AWS, GCP, Azure — fundamentals and compute/storage/network services
├── Linux & Operating Systems
│   ├── Linux administration: users, permissions, processes, systemd
│   ├── Shell scripting: bash, cron, pipes, redirects
│   └── Performance: top, vmstat, iostat, netstat, strace
├── Containers
│   ├── Docker: images, containers, Dockerfile, networking, volumes
│   ├── Container registries: Docker Hub, ECR, GCR, Harbor
│   └── Container security: image scanning, non-root, read-only FS
├── Container Orchestration
│   ├── Kubernetes: Pods, Deployments, Services, Ingress, RBAC
│   ├── Helm: package management for K8s
│   └── ArgoCD / GitOps: declarative continuous delivery
├── CI/CD Pipelines
│   ├── Jenkins: shared libraries, declarative pipelines
│   ├── GitHub Actions: workflows, OIDC, reusable actions
│   └── GitLab CI: runners, pipeline YAML, security scanning
├── Infrastructure as Code
│   ├── Terraform: providers, state, modules, workspaces
│   └── Ansible: playbooks, roles, inventory, idempotency
└── Platform Engineering Topics
    ├── IDP: self-service platforms, Backstage, Crossplane
    ├── DORA metrics: Deployment Frequency, Lead Time, CFR, MTTR
    └── FinOps: tagging, rightsizing, unit economics
```

## First Principles

- DevOps is fundamentally about shortening feedback loops: the faster code reaches production and feedback returns to developers, the faster software improves.
- Every DevOps tool exists to solve a specific friction point: Docker solves "works on my machine," Kubernetes solves container orchestration at scale, Terraform solves infra consistency across environments.
- Automation is not a goal — reproducibility and reliability are the goals; automation is the means.
- Learn systems, not tools: the underlying concepts (immutability, idempotency, declarative state) transfer across tools; specific CLI flags do not.
- Platform engineering is the culmination of DevOps maturity: instead of each team applying DevOps individually, the platform team industrializes it for everyone.

### 1. DevOps Terms

This section covers the foundational concepts and terminology essential for understanding the field.

* Introduction to DevOps: What is DevOps?
* Career Alignment: Is DevOps Good For Me?
* Core Concepts: Familiarization with terms like:
  * Infrastructure
  * Scaling
  * Monitoring
  * Automation

### 2. Programming / Scripting

This branch is divided into two primary languages: Python and Shell Scripting, categorized by difficulty levels.

#### A. Python Programming

* Basics:
  * Loops
  * Conditionals
  * Functions
  * OOPs (Object-Oriented Programming)
  * Exception / File Handling
* Intermediate:
  * Boto3 (AWS SDK for Python)
  * Logging
  * Flask (Web Framework)

#### B. Shell Scripting

* Basics:
  * Automating Backups
  * Copying, Moving, and Transferring Code/Files
  * User Management and Automation
* Intermediate:
  * Integration with AWS CLI
  * Makefiles
  * Integration with other Tools & Services

### 3. Networking

This section focuses on the connectivity and security protocols required to manage infrastructure.

* OSI Model (Theoretical framework for networking)
* Network Protocols (TCP/IP, HTTP, etc.)
* Subnets / CIDR (IP addressing and network segmentation)
* SSH / SCP (Secure remote access and file transfer)
* SSL / HTTPS (Encryption and secure web traffic)
* Network Troubleshooting (Diagnosing connectivity issues)
* DNS (Domain Name System)



### 4. Cloud Services

This section focuses on mastering major providers like AWS, Azure, or GCP to manage infrastructure.

* Compute Servers: Managing virtual machines and instances.
* Database Servers: Handling managed and self-hosted database solutions.
* VPCs & Networking: Designing virtual private clouds and network isolation.
* Managed Services: Utilizing platform-specific automated tools.
* IAM / RBAC: Identity and Access Management and Role-Based Access Control for security.

### 5. Linux Operating System

A deep dive into the environment where most DevOps tools and servers operate.

* Installation / Setup: Basic OS configuration.
* Command Line Interface (CLI): Mastery of the terminal.
* Filesystem / Storage / User Permissions: Understanding directory structures and security.
* Package Management: Using tools like apt or yum.
* Virtualization: Concepts and practical application.
* Utilities & Tools: Power tools like grep, find, awk, and sed.

### 6. Containers / Orchestration

Focuses on packaging applications and managing them at scale.

#### A. Docker

* Dockerfiles, Images, Containers: Building and running portable apps.
* Volumes, Networks: Data persistence and inter-container communication.
* Compose, Scout, Init: Multi-container orchestration and environment setup.

#### B. Kubernetes

* Pods, Deployment, Services, Ingress: Core building blocks of a cluster.
* Storage, PersistentVolumes: Handling stateful data in a cluster.
* Networking Policies: Controlling traffic between services.
* Role Based Access Control (RBAC): Fine-grained cluster security.
* HELM, Kustomize: Package management and configuration for K8s.
* Istio: Advanced service mesh for traffic and security management.

### 7. CICD Pipelines

Tools and platforms used to automate the build, test, and deployment process.

* Jenkins:
  * Declarative Pipelines
  * Shared Libraries
  * Tools & Plugins
  * Agents
  * Email Alerts
* GitLab:
  * GitLab CI Pipelines
  * Self-hosted Runners
* GitHub:
  * Repositories & Source Code Management
  * GitHub Actions for automation
  * Webhooks for event-driven tasks
* ArgoCD:
  * K8s Deployments (GitOps approach)
  * Workflows and ArgoCD CLI

### 8. Infrastructure As Code (IaC)

This section focuses on automating the provisioning and configuration of infrastructure through code.

* Terraform:
  * HCL (HashiCorp Configuration Language)
  * Providers (Plugins to interact with cloud APIs)
  * Modules (Containers for multiple resources)
  * State Management (Tracking the current state of infrastructure)
* Ansible:
  * Configuration Management
  * Playbooks (YAML files for task automation)
  * Roles & Templates

### 9. Monitoring

Essential for maintaining system health, observability, and performance tracking.

* Grafana:
  * Dashboards and Visualization
  * k6 Load Testing (Performance testing tool)
* Prometheus:
  * Metrics collection
  * Alerting (Notification systems)
* ELK Stack:
  * Elasticsearch (Search and analytics engine)
  * Logstash (Server-side data processing pipeline)
  * Kibana Dashboards (Data visualization for Elasticsearch)

### 10. MLOps

The intersection of Machine Learning, DevOps, and Data Engineering to manage the ML lifecycle.

* KubeFlow: A machine learning toolkit for Kubernetes.
* MLFlow: An open-source platform for managing the end-to-end ML lifecycle.

### 11. Real World Test (Career & Community)

Practical steps to translate technical skills into professional opportunities.

* LinkedIn:
  * SSI Score (Social Selling Index)
  * Profile Optimisation
  * Posting, Commenting, and Networking
* Resume:
  * ATS Friendly formatting
  * Keywords, Projects, and Best Practices
* Community:
  * Learn In Public
  * Meetups and Events
  * Challenges and Hackathons
* Generative AI tools:
  * Leveraging ChatGPT, Gemini, and Dall-e for productivity and learning.

***

## 🔷 Beyond the 11 Steps: Senior → Staff Roadmap (7 YOE)

Once you are confident in all 11 sections above, the focus shifts from **learning tools** to **designing the systems that operate tools at scale**. This is the leap that separates Senior from Staff.

**Continue with these advanced guides:**

1. `[NEW]` [Senior DevOps Roadmap](../../roadmap.md): The 6-phase roadmap covering Platform Engineering (IDPs, Backstage), Enterprise Architecture (active-active, cell-based), DevSecOps at SLSA scale, FinOps (Spot fleet, Showback/Chargeback), Advanced Observability (SLO Burn Rates, Chaos Engineering), and Technical Leadership (ADRs, Design Reviews).
2. `[NEW]` [Staff Engineering & Platform Leadership](../../Career_and_Community.md): Deep guide on ADRs, DORA/SPACE metrics, running GameDays, the Golden Path/Guardrails mental model, Value Stream Mapping, and structuring executive communications.
3. `[Vocabulary]` In the [DevOps & SRE Glossary](../../GLOSSARY.md), a curated **Staff/Principal SRE Dictionary** covers the exact terms (Golden Path, Error Budget Burn Rate, Hermetic Build, SPIFFE/SPIRE, GameDay) expected in senior-level interviews.
# Content from DevOps_Roadmap_V4.pdf

## Page 1

DEVOPS
ROADMAP
created by  


***

## Page 2

We already successfully guided 10,000s of our students
from zero DevOps know-how to becoming
Senior DevOps and Cloud Engineers
#1 Educator for
DevOps & Cloud Engineering
Download our detailed Syllabus
If you too, want to become a highly-paid and confident
DevOps and Cloud engineer, then
to see how we guarantee your
career transformation
or copy link: 
https://www.techworld-with-nana.com/devops-
bootcamp#devops-curriculum-and-projects


***

## Page 3

TABLE OF CONTENTS
I. START HERE
4
17
18
19
20
21
28
29
II. DEVOPS ROADMAP
III. STARTING FROM...
Systems Administrator
Software Developer
Test Automation Engineer
Network Engineer
No or Little IT Background
V. RECAP AND RESOURCES
Summary - DevOps Roadmap
TWN DevOps and Cloud Resources
D E V O P S  R O A D M A P  B Y
T E C H W O R L D  W I T H  N A N A
W W W . T E C H W O R L D - W I T H - N A N A . C O M
5-14
IV. DEVOPS CAREER PATHS
DevOps and Cloud Engineer
SRE and Platform Engineer
DevSecOps and MLOps Engineer
24
25
26


***

## Page 4

Start Here
This is a step by step path I would take as a DevOps professional and educator, if
I was starting from zero again. Showing you what would be the most efficient
path to become a DevOps engineer based on the knowledge that I have now.
I hope with this I can help you in this highly rewarding, but challenging journey
into DevOps.
And I wanted to make it more individual for you
based on your background from which you are
transitioning into DevOps:
system administrator
software developer
test automation engineer
network engineer
someone with zero or very little IT knowledge
So after the DevOps roadmap, you will find
information on how to start in DevOps having any
of these backgrounds.
One important thing beforehand:
Since DevOps covers the whole software development lifecycle, it
means you work with lots of technologies. Plus DevOps is still
evolving and there are lots of new tools being developed all the
time.
So you have to be comfortable with constantly learning and
expanding your knowledge, even after you have become a DevOps
engineer.


***

## Page 5

01
Concepts of Software
Development
As a DevOps engineer you will not be
programming the application, but as
you are working closely with the
development team to improve and
automate tasks for them, you need to
understand the concepts of:
www.techworld-with-nana.com/devops-roadmap
And generally understand what the
whole software development lifecycle
covers from idea to code, all the way to
releasing it to the end users!
How developers work and
collaborate
(Agile, Jira workflows)
What Git workflow
they use
How applications are
configured (Build &
Packaging Tools)
Automated testing and
test scopes


***

## Page 6

You also need to know the basics of
Networking & Security in order to
configure the infrastructure, like:
Configure Firewalls to secure access
Understand how IP addresses, ports
and DNS works
Load Balancers
Proxies
HTTP/HTTPS
As a DevOps engineer you are
responsible for preparing and
maintaining the infrastructure (servers)
on which the application is deployed.
So you need to know the basics of how
to administer a server and install
different tools on it.
Basic concepts of Operating Systems
you need to understand:
Since most servers use Linux OS, you
need to know  and feel comfortable
using Linux, especially its Command
Line Interface.
02
OS & Linux Basics
Shell Commands
Linux File System & Permissions
SSH Key Management
Virtualization
However, to draw a line here between DevOps and IT Operations: You don't
need to be the SysAdmin. So no advanced knowledge of server
administration is needed here. It's enough to know the basics. There are own
professions like SysAdmins, Networking or Security Professionals for more
advanced use cases.
www.techworld-with-nana.com/devops-roadmap


***

## Page 7

Some things you should know:
Run containers
Inspect active containers
Docker Networking
Persist data with Docker Volumes
Dockerize apps using Dockerfiles
Run multiple containers using
Docker-Compose
Work with Docker Repository
As containers have become the new
standard of software packaging, you will
run your application as a container.
This means you need to generally
understand:
concepts of virtualization 
concepts of containerization
how to manage containerized
applications on a server.
Docker is by far the most popular
container technology!
03
Containerization - Docker
Containers and virtual machines have similar resource isolation and allocation
benefits, but function differently. VMs virtualize the whole OS. Containers
virtualize only the application level of the OS. Therefore, containers are more
lightweight and faster.
A container is a
standard unit of
software that
packages up code and
all its dependencies,
so the application runs quickly and
reliably on any computing
environment. 
www.techworld-with-nana.com/devops-roadmap


***

## Page 8

When the feature or bugfix is done, a
pipeline running on a CI server (e.g.
Jenkins) should be triggered
automatically, which:
1.runs the tests
2.packages the application
3.builds a container Image
4.pushes the container Image to an
image repository
5.deploys the new version to a
server
CI/CD is kind of the heart of DevOps.
In DevOps, all code changes, like new
features or bug fixes, need to be
integrated in the existing application
and deployed for the end user
continuously and in an automated
way.
Hence the term:
Continuous Integration and
Continuous Deployment (CI/CD)
There are many CI/CD platforms out
there. The most popular one currently
is Jenkins
04
CI/CD Pipelines
Skills you need to learn here:
Setting up the CI/CD server
Integrate code repository to trigger
pipeline automatically
Build & Package Manager Tools to
execute the tests and package the
application
Configuring artifact repositories (like
Nexus) and integrate with pipeline
Configuring deployment to different
environments (cloud, K8s cluster)
Other popular ones: GitLab, GitHub
Actions, Travis CI, Bamboo
www.techworld-with-nana.com/devops-roadmap


***

## Page 9

Nowadays many companies use virtual
infrastructure on the cloud, instead of
managing their own infrastructure. These
are Infrastructure as a Service (IaaS)
platforms, which offer a range of
additional services, like backup, security,
load balancing etc.
These services are platform-specific. So
you need to learn the services of that
specific platform and learn how to
manage the whole deployment
infrastructure on it.
E.g. for AWS you should know the
fundamentals of:
IAM service - managing users and
permissions
VPC service - your private network
EC2 service - virtual servers
AWS is the most powerful and most
widely used IaaS platform, but also a
difficult one.
05
Learn one Cloud Provider
Other popular ones: Microsoft
Azure, Google Cloud
Once you learn one IaaS
platform, it's easy to learn
others
AWS has loads of services, but you only
need to learn the services you/your
company actually needs. E.g. when the
K8s cluster runs on AWS, you need to
learn the EKS service as well.
www.techworld-with-nana.com/devops-roadmap


***

## Page 10

Since containers are popular and easy to
use, many companies are running
hundreds or thousands of containers on
multiple servers. This means these
containers need to be managed
somehow.
For this purpose there are container
orchestration tools.
Kubernetes (also known as K8s) is the
most popular container orchestration
tool
06
Container Orchestration -
Kubernetes
So you need to learn:
How Kubernetes works
How to administer and manage the
K8s cluster
How to deploy applications on K8s
Container orchestration tools like
Kubernetes, automate the deployment,
scaling and management of
containerized applications.
Specific K8s knowledge needed:
Learn core components like,
Deployment, Service, ConfigMap,
Secret, StatefulSet, Ingress
Kubernetes CLI (Kubectl)
Persisting data with K8s Volumes
Namespaces
www.techworld-with-nana.com/devops-roadmap


***

## Page 11

So one of your responsibilities as a
DevOps engineer is to:
setup software monitoring
setup infrastructure monitoring, e.g.
for your Kubernetes cluster and
underlying servers
visualize the data
Once software is in production, it is
important to monitor it to track the
performance, discover problems in your
infrastructure and the application.
Prometheus:
A popular monitoring
and alerting tool
07
Monitoring &
Observability
www.techworld-with-nana.com/devops-roadmap
Grafana:
Analytics and
interactive visualization
tool
ELK Stack:
A popular log
management stack
You should also understand how
systems can collect and aggregate data
with the goal of using it to troubleshoot,
gain business insights etc.


***

## Page 12

Manually creating and maintaining
infrastructure is time consuming and
error prone. Especially when you need
to replicate the infrastructure, e.g. for a
Development, Testing and Production
environment.
In DevOps, we want to automate as
much as possible and that's where
Infrastructure as Code comes into the
picture.
With IaC we use code to create and
configure infrastructure and there are 2
types of IaC tools you need to know:
1.  Infrastructure provisioning
2.  Configuration management
DEV
TEST
PROD
08
Infrastructure as Code
www.techworld-with-nana.com/devops-roadmap
Terraform is the most
popular infrastructure
provisioning tool
Benefits of having everything as code :
Encourage collaboration in a team
Document changes to infrastructure
Transparency of the infrastructure
state
Accessibility to that information in a
centralized place versus being
scattered on people's local machines
in the form of some scripts.
Ansible is the most
popular configuration
management tool


***

## Page 13

Since you are closely working with
developers and system administrators to
also automate tasks for development and
operations, you will need to write scripts
and small applications to automate them.
For that, you will need some scripting or
basic programming skills.
Examples: utility scripts like flushing the
cache, starting the builds and
deployments etc.
09
Scripting Language
www.techworld-with-nana.com/devops-roadmap
Python is one of the most popular
programming languages and easy to
learn
There are many programming languages,
but I would recommend starting with
Python. 
Python is widely used, easy to learn and
used for many different use cases,
especially in DevOps.
And the good thing is, programming
concepts stay the same, so when you
learn one language well, you can easily
learn new ones quite quickly.
You don't need the same level
as a software developer.
Learning how to write scripts
with Python will be enough.
This could be an OS-
specific scripting language
like bash or Powershell.
But what's more demanded is an OS-
independent language like Python, Ruby
or Go.
These languages are more powerful and
flexible. If you know one of these, it will
make you much more valuable as a
DevOps engineer.


***

## Page 14

You write all automation logic as code.
And just application code, automation
code should also be managed and hosted
on a version control tool, like Git.
Infrastructure as Code
K8s config files
Python scripts
10
Version Control - Git
www.techworld-with-nana.com/devops-roadmap
You need to learn Git. It's the most
popular and widely used version
control tool
Do NOT store secrets and
passwords in your Git
repository
Git repository
Git is a CLI Tool, which you install locally.
It enables the tracking of changes in the
source code and enables better
collaboration on code.
Your files are stored centrally in a remote
Git repository on the web. Most popular
Git repositories are GitHub and GitLab.
So you need to learn:
The core Git commands, like git clone,
git branch, git pull/push, git merge etc
But also how to collaborate on a
project, like create pull requests, code
reviews, branching


***

## Page 15

Read their stories and get inspired
or copy link: 
https://www.techworld-with-nana.com/success-stories
This is how learning those skills,
literally changed lives and careers
of our students


***

## Page 16

Software Developer
Starting from..
Having those DevOps skills is the final goal, but many of you start
your DevOps journey having various different backgrounds. 
So the starting point is different for all of you. You may be starting
as a systems administrator or software engineer or test
automation engineer etc or may not have an IT background at all
and want to transition into DevOps:
Systems Administrator
Network Engineer
Test Automation Engineer
www.techworld-with-nana.com/devops-roadmap


***

## Page 17

Some other tasks you might do are things like:
monitoring systems,
health, backup and disaster recovery,
database administration,
network administration or
security administration
So you already have a lot of skills you can use
in the deployment and operations side of
DevOps.
Systems Administrator
Starting as a...
Systems Administrator
You know how to administer servers and other
systems. So you already have some skills in:
setting up infrastructure
configuring and preparing it for deployment
working with operating systems, installing
and running software
security, networking configuration
The big part missing here to start in DevOps is
learning the software development basics:
Understanding the Git workflows
How developers work 
How to create a CI/CD pipeline
www.techworld-with-nana.com/devops-roadmap


***

## Page 18

Software Developer
Starting as a...
Software Developer
If you are a software developer, you have a
pretty good background, because you already
know important parts of DevOps, which are
software development workflows and release
pipelines.
But you are missing skills in server management.
So you need to start by learning about:
Linux, OS basics and virtual machines
creating and configuring servers
configuring infrastructure security,
networking etc.
www.techworld-with-nana.com/devops-roadmap
And since most modern applications run on cloud, you need to learn how to do all
these on a cloud infrastructure.
So that would be your starting point when learning DevOps as a software developer.
And once you have that foundation you can build on that by learning about how
containers work on top of the virtual machines and how to run applications in
containers and how to run containers on a platform like Kubernetes etc.
Your programming skills will also
be great help in writing automated
scripts for various parts of the
application development and
deployment processes.


***

## Page 19

Test Automation Engineer
Starting as a...
Test Automation Engineer
Another common background people have
when transitioning into DevOps is a test
automation engineering.
Here you may have a bit more catching up to do
and more skills to learn compared to developers
or systems administrators, but you can
definitely reuse many of your skills in DevOps.
Like developers, you are missing skills in server management. So
you need to start by learning about:
virtual machines and Linux basics
creating and configuring servers
configuring infrastructure security, networking etc.
www.techworld-with-nana.com/devops-roadmap
You most probably know how the developers work, like the agile processes, Jira
workflows and so on. And as part of your test automation knowledge you understand
the different testing scopes.
You also understand how to test different aspects of an application and that
knowledge is really helpful for setting up an automated CI/CD pipeline, because in
order to automate and streamline delivering your application changes all the way
to the production environment, you need extensive automated testing:


***

## Page 20

Network Engineer
Starting as a...
Network Engineer
Another common background
people have when transitioning
into DevOps is network
engineering. This is probably the
farthest from DevOps compared
to the other three, but you still
have some skills that you can
bring into DevOps as a network
engineer.
So a good starting point for network engineers is to move to cloud
engineering first and then move on to containers and Kubernetes
www.techworld-with-nana.com/devops-roadmap
As a network engineer you know how to configure devices and networking between
devices. So you have valuable knowledge in configuring networking for
infrastructure on premise.
Transition to Cloud Network Engineer
But as most companies are moving their
infrastructure to cloud, many network engineers
transition to cloud network engineering,
configuring virtual routes, switches etc.
With this knowledge you have an advantage to understand networking in
containers and Kubernetes, which is how most modern applications are
running. Networking in containers and K8s is pretty complex, especially
when we need to secure and troubleshoot those networks.
Some network engineers even know scripting in bash or python for example, which
is another helpful skill when it comes to automation part of DevOps.


***

## Page 21

Now this is a very tricky one, because DevOps is NOT an entry-level profession in
IT. It's not the first thing you learn when you want to get into the IT field.
Now why is that?
Non IT Background
Starting with...
No or little IT Background
Some people want to get into DevOps having
very little to no IT background. This means there
are probably some of you reading this, thinking
about getting into DevOps without much IT pre-
knowledge and want to know what the path is to
DevOps.
www.techworld-with-nana.com/devops-roadmap
DevOps is about automating processes in software
development and deployment lifecycle that
people have done manually before.
This means, before you automate processes and tasks that are done manually, you
first need to understand what those processes and tasks are in the first place. If you
don't understand those, you won't know what you're automating or why you even
need DevOps.


***

## Page 22

Go find some example projects, where you create a super simple web application
and learn how to deploy it to a virtual server. In this process you will learn the steps
of developing, packaging, maybe automatically testing and then deploying an
example web application on a Linux server on a cloud platform.
This will teach you the basics of the complete software development lifecycle, but
most importantly it will make you understand each step in the complete workflow
and what goes into that.
Starting with...
No or little IT Background
www.techworld-with-nana.com/devops-roadmap
1 - Understand complete software
development lifecycle
2 - How software development teams collaborate
After that, go ahead and watch some tutorials about agile and
scrum methods and how software development teams
collaborate and work in IT projects.
3 - DevOps Pre-Requisites and 4 - DevOps Skills
These skills will actually be enough to start learning DevOps with our
DevOps Bootcamp for example, because in our bootcamp, you actually
learn Linux, Git and all these basic tools from scratch. 
But again you need to understand those workflows first in order to
understand, why we're using Git, why we need Jenkins, why we're learning
Linux and scripting, we we use containers etc.


***

## Page 23

www.techworld-with-nana.com/devops-roadmap
6 DevOps Career Paths
There's this moment that hits when you realize "DevOps" isn't just
one clear-cut role.
You'll see job listings for Cloud Engineers, SREs, Platform
Engineers, DevOps Engineers – all requiring "DevOps skills".
DevOps serve as the foundation to at least six different high-
growth career paths.
Each with its own focus, challenges, and impressive salary
potential:
4. Site Reliability Engineer
5. DevSecOps Engineer
6. MLOps Engineer
1.DevOps Engineer
2.Cloud Engineer
3.Platform Engineer


***

## Page 24

www.techworld-with-nana.com/devops-roadmap
DevOps Engineer
This is James's story.
After 4 years as a system administrator feeling stuck at $75K, James made the
leap to DevOps.
Now he spends his days building CI/CD pipelines, managing Kubernetes clusters,
and automating infrastructure with Terraform.
He loves that his work directly impacts how quickly new features reach
customers.
"I'm the bridge between developers and operations," he told me recently. "When
either team has a bottleneck, I'm the one who gets to solve it."
Cloud Architect
Miguel's transformation still amazes me.
He was a traditional IT manager overseeing on-premise infrastructure when
cloud adoption started leaving him behind.
After mastering DevOps principles and cloud platforms, he now designs multi-
region architectures that scale automatically with demand.
He's the go-to person for making critical decisions about cloud services,
security, and cost optimization.
"I basically build digital cities in the cloud," he explains. "Planning the streets,
utilities, and safety systems so everything works together."
Most direct path!
Focus: Cloud platform expertise and architecture design


***

## Page 25

www.techworld-with-nana.com/devops-roadmap
Site Reliability Engineer
Meet Priya.
She was a QA engineer who found herself drawn to the reliability side of DevOps
during our program.
Now as an SRE at a fintech company, she's obsessed with uptime, performance
metrics, and building systems that gracefully handle failure.
Her team gets paged less than any other because they've built resilience into
everything.
"I love the high stakes," she says. "When millions of dollars in transactions flow
through systems you're responsible for, you learn to build things right the first
time."
Platform Engineer
Lisa found her perfect fit here.
With a background in both development and IT operations, she now builds
internal developer platforms that make other engineers more productive.
"I create the systems that let developers focus on code instead of
infrastructure," she explains. "It's like I'm building a product, but my users are
other engineers."
Her platforms have cut deployment times from days to minutes and significantly
improved developer satisfaction scores.
Focus: System reliability, performance, and incident management
Focus: Internal developer platforms and tool creation


***

## Page 26

www.techworld-with-nana.com/devops-roadmap
DevSecOps Specialist
Then there's Omar.
He combined his security background with DevOps practices to become his
company's security champion.
Now he ensures security is built into every stage of the development pipeline
rather than tacked on at the end.
He automates security scanning, manages vulnerability response, and trains
teams on secure coding practices.
"In a world of increasing cyber threats, I help companies ship code faster
without creating new vulnerabilities," he says.
MLOps Engineer
This is David's journey.
After 3 years as a software engineer feeling disconnected from the AI revolution, 
David made the switch to MLOps.
Now he spends his days building ML pipelines, managing model deployments,
and creating the infrastructure that turns experimental notebooks into
production systems.
He loves that his work is the bridge between data science research and real-
world impact:
"I take the models that data scientists create and make them work for millions of
users. When a recommendation system helps someone discover their new
favorite product, I built the pipeline that made it possible."
Focus: Takes DevOps skills and applies them specifically to
machine learning workflows.
Focus: Security integration throughout development lifecycle.


***

## Page 27

www.techworld-with-nana.com/devops-roadmap
Cloud Engineer/Architect
Cloud Engineer vs DevOps Engineer
Cloud Engineer Roadmap
Platform Engineer
What is Platform Engineering and how
it fits into DevOps and Cloud
SRE
What is SRE and how it
compares to DevOps
DevSecOps Engineer
What is DevSecOps
MLOps Engineer
What is MLOps
Learn more about
each Roles
DevOps Engineer
I Analyzed 100+ Job Posts


***

## Page 28

Summary
DevOps Roadmap
www.techworld-with-nana.com/devops-roadmap
1 - Getting the prerequisites right
So as a system administrator or a network engineer, learn the
software development workflows. As a developer, learn the
basics of infrastructure, virtual servers etc.
Of course with zero IT background, you have to get all this
prerequisite knowledge from server administration to
development first. So you have a more difficult entry, but it is
possible if you know what to learn.
First step is to get the DevOps prerequisites right. So depending on which background and pre-
knowledge you have, you need to first make sure to get any missing prerequisite knowledge.
2 - Cloud, Docker, K8s
After learning the prerequisites, you can
already get started with important DevOps
skills of working with containers and container
orchestration tools. So basically learning
Docker and Kubernetes to help your teams
deploy and efficiently run the application.
And since most of the modern applications and
Kubernetes clusters are running on cloud, you
need to learn cloud infrastructure, how to work
with cloud infrastructure, how to configure it,
how to scale it and so on.
3 - Automation
As a DevOps professional automation skills are
one of the most important ones. And as the
heart of DevOps, learning to build CI/CD
pipelines is an essential skill.
Finally you will learn how to automate parts of
the complete DevOps processes one by one
using the concepts and tools of what's called X
as code: IaC, Configuration as Code, Security
as Code, Policy as Code and so on, which
basically means just automating everything in
the form of code!
4 - Go from there. Keep learning
DevOps is evolving and new tools are being developed all the time. So as a DevOps professional,
you should learn how to evaluate and test many new tools, always with the same goal to optimize
and automate existing processes and make them more efficient.


***

## Page 29

DevOps and Cloud engineering is
extremely rewarding but also very
challenging to learn  Resources for your
DevOps & Cloud Career
In just 6-months, you’ll be able to build complex
DevOps processes with confidence
or copy link: 
https://www.techworld-with-nana.com/devops-bootcamp
That’s why our Bootcamps give you a meticulously structured
learning guide to make learning these challenging professions
as simple as possible!
Take Action Today


***

# Senior DevOps Engineer Roadmap (7 YOE → Staff / Principal)

This roadmap picks up where the 11-step foundational roadmap ends. Having mastered the core tools (Docker, Kubernetes, Terraform, and CI/CD pipelines), you now shift your mental model from **"deploying things"** to **"designing and governing the systems that deploy things"**.

***

## The Mindset Shift at 7 YOE

| Mid-Level (3-5 YOE) | Senior / Staff (7+ YOE) |
|---|---|
| Writes a CI/CD pipeline for one team | Designs the templated pipeline system used by 50 teams |
| Deploys an AKS cluster | Provisions cluster fleets using Cluster API |
| Configures a Prometheus alert | Designs the SLO framework and burn-rate strategy |
| Fixes a Terraform bug | Designs the state isolation and GitOps governance model |
| Attends post-mortems | Runs post-mortems and identifies systemic process gaps |

***

## Phase A: Platform Engineering

Platform Engineering is the discipline of building an internal product for developers — often called an **Internal Developer Platform (IDP)**. The platform team is not a gatekeeper; it is the enabler.

### What to Master
- **Internal Developer Platforms (IDPs):** Backstage (CNCF project by Spotify). Building a software catalog, service templates (Golden Paths), and self-service portals.
- **Crossplane:** Kubernetes-native infrastructure provisioning. Instead of writing Terraform, platform teams expose custom CRDs (e.g., `kind: PostgresDatabase`) that developers use to request infrastructure without writing a single HCL line.
- **Golden Paths:** Standardized, opinionated starting templates for microservices, CI pipelines, and infrastructure. Engineers can choose to deviate but must explicitly justify it.
- **DORA & SPACE Metrics:** Define what "good" looks like for your platform's customers (the developers):
  - *DORA:* Deployment Frequency, Lead Time for Changes, Change Failure Rate, Time to Restore.
  - *SPACE:* Satisfaction, Performance, Activity, Communication, Efficiency.

### Key Interview Narratives
- "I shifted our team's identity from the team that blocked deployments to the team that made deployments invisible for developers."
- "I reduced our onboarding time for new microservices from 3 weeks to 2 days by building a service template in Backstage."

***

## Phase B: Enterprise Architecture at Scale

### Multi-Region Active-Active
- **Pattern:** Two or more regions simultaneously serve live traffic. There is no "standby" region — all regions are active.
- **Components:** Azure Front Door / AWS Global Accelerator for traffic steering, SQL auto-failover groups, conflict-free replicated data types (CRDTs) for eventually consistent state.
- **The Hard Problem:** Write conflicts in a distributed database. Most architectures accept **read anywhere, write to primary region** rather than true active-active writes for databases.

### Cell-Based Architecture
Replace one large cluster with N smaller "cells", each serving a fixed subset of customers. A failure in Cell 3 only impacts Cell 3's customers (5-10% of traffic), not the entire service.
- Cells share nothing: separate databases, queues, and compute.
- Traffic routing via a "router tier" that maps tenant IDs to cell assignment.

### Zero-Trust Networking
- **Principle:** Every request, internal or external, must be authenticated and authorized. The internal network is not trusted.
- **Implementation:** mTLS between all microservices (via Istio/Linkerd), workload identity (SPIFFE/SPIRE), and deny-all NetworkPolicies with explicit allow rules only.

***

## Phase C: DevSecOps at Enterprise Scale

### Supply Chain Security (SLSA Framework)
The SolarWinds and Log4j attacks were supply chain attacks. SLSA (pronounced "salsa") is a framework of standards to ensure your software hasn't been tampered with anywhere between "developer laptop" and "production cluster".

- **SLSA Level 1:** CI/CD system generates provenance attestations. The build process is scripted.
- **SLSA Level 2:** The build runs on a hosted CI system (not the developer's machine). Provenance is signed.
- **SLSA Level 3:** The CI system has strong security guarantees. Build environment is hermetic (no internet access during build).

### Policy-as-Code at Scale (OPA/Kyverno)
- **Mutation Policies:** Automatically inject security labels, tolerations, and sidecar proxies without requiring developers to know about them.
- **Validation Policies:** Reject pods that run as root, use `latest` image tags, or lack resource limits.
- **Generation Policies:** When a new Namespace is created, automatically provision the `NetworkPolicy`, `LimitRange`, and `RoleBinding` for that namespace's team.

***

## Phase D: FinOps (Cloud Financial Engineering)

At 7 YOE, you own the cloud bill. FinOps is the discipline of making engineering decisions with financial accountability.

### Key Concepts
- **Showback:** Reporting how much each team/service costs, without billing them.
- **Chargeback:** Actually billing internal teams for their cloud spend (requires Kubernetes label-based cost attribution).
- **Spot/Preemptible Fleet Architecture:** Running stateless workloads on Spot Instances (70% cheaper). The architecture must gracefully handle 2-minute eviction notices via the Kubernetes `PodDisruptionBudget` and Spot node draining.
- **Rightsizing via VPA:** Using the Vertical Pod Autoscaler in "Recommendation" mode to identify massively over-provisioned workloads.
- **Graceful Descheduling:** A Kubernetes `Descheduler` job that runs nightly to rebalance pods across nodes, consolidating underutilized nodes and scheduling them for shutdown.

### The Cost Optimisation Narrative
Senior engineers frame cost savings in business terms: "By migrating our batch processing jobs to a Spot fleet and implementing the Descheduler, I reduced our compute bill by $240,000 annually — equivalent to hiring two additional engineers."

***

## Phase E: Advanced Observability

### OpenTelemetry (OTel) First
Design new systems to emit OTel-native traces, metrics, and logs. This vendor-agnostic approach prevents lock-in to Datadog or New Relic.

### SLO Engineering
- Move from "Are we up?" (threshold alerts) to "Are we consuming error budget?" (burn rate alerts).
- Design tiered SLOs: P99 latency for Premium tier, P95 for Standard tier.
- Establish an Error Budget Policy: if budget is exhausted, freeze all feature releases until reliability work is completed.

### Chaos Engineering (GameDays)
Proactively discover failure modes before customers do:
1. Define steady state (normal metrics baseline).
2. Hypothesize: "If we kill one AZ, latency should stay below 300ms."
3. Inject failure (AZ blackhole, pod kill, network partition).
4. Measure: did the steady state hold?
5. Fix any surprises found before the hypothesis validated.

***

## Phase F: Leadership & Influence

7 YOE is also the point where *technical output* is no longer sufficient. You must demonstrate influence.

### Architecture Decision Records (ADRs)
An ADR is a short document (1-2 pages) capturing: the context, the decision, the trade-offs considered, and the consequences. They become the institutional memory of why the architecture is the way it is.

### Running Design Reviews
Structure: Problem statement → Proposed solution → Trade-offs → Alternatives considered → Decision.
- Present to stakeholders at different levels (engineer, manager, CISO, CTO).
- Specifically tailor the risk/cost framing for non-technical audiences.

### Mentorship & On-Call Standards
- Define minimum standards for what constitutes a page-worthy alert.
- Design runbook coverage — every alert must have a linked runbook.
- Lead blameless post-mortems and track action item completion rates.
# Platform Engineering and FinOps (7 YOE)

If Senior Engineers build architectures, Staff and Lead Engineers build the platforms that enable other teams to build architectures.

This document bridges the gap between infrastructure automation and organizational scale. 

## 1. Platform Engineering & Internal Developer Platforms (IDPs)

DevOps was originally "You build it, you run it." However, forcing product developers to master Kubernetes, Terraform, Prometheus, and Helm led to massive cognitive load and reduced feature velocity.

- **Platform Engineering:** Treating your internal developers as your customers. Your product is the internal platform.
- **Internal Developer Platform (IDP):** A self-service portal (often built on tools like Backstage by Spotify). A developer logs in, clicks "Create New Go Microservice," and the platform automatically:
  1. Stamps out a Git repository from a template.
  2. Sets up a CI/CD pipeline.
  3. Provisions the Dev/Staging/Prod Kubernetes namespaces.
  4. Wraps the service in organizational required security tools (SonarQube, Trivy).
  5. Registers the service in the central service catalog.
- **Golden Paths (Paved Roads):** You don't force developers to use the IDP. You make the IDP so good, secure, and easy to use that they *want* to use it. If they leave the paved road to build their own bespoke Terraform, they assume full operational responsibility for it.

## 2. Platform Metrics (DORA and SPACE)

Platform Engineers do not guess if their platform is successful; they measure it.

### DORA Metrics
1. **Deployment Frequency:** How often does the organization deploy to production? (Goal: On Demand / Multiple times a day).
2. **Lead Time for Changes:** Time from commit to running in production. (Goal: Less than one hour).
3. **Change Failure Rate:** What percentage of deployments cause an incident? (Goal: 0-15%).
4. **Mean Time To Recovery (MTTR):** How quickly can we restore service? (Goal: Less than one hour).

### SPACE Framework
DORA only measures velocity and stability. SPACE measures holistic developer productivity:
- **S**atisfaction and well-being
- **P**erformance
- **A**ctivity
- **C**ommunication and collaboration
- **E**fficiency and flow

## 3. FinOps (Cloud Financial Management)

At 7 YOE, cost is an architectural dimension equivalent to latency or security. 

### The FinOps Lifecycle
1. **Inform:** Visibility and allocation. Tagging everything. Who spent what? (Showback and Chargeback models).
2. **Optimize:** Reducing waste and lowering rates.
3. **Operate:** Continuous improvement. Aligning engineering speeds with financial goals.

### Optimization Strategies Senior Engineers Must Know

#### Rate Optimization
- **Reserved Instances (RIs) / Savings Plans:** Committing to 1 or 3-year usage terms for up to 72% discounts.
- **Spot Instances / Preemptible VMs:** Bidding on spare cloud capacity for up to 90% discounts. Must be used for stateless, fault-tolerant workloads (batch processing, data workers, specific k8s node pools) paired with Spot Termination Handlers to drain pods before the node disappears.

#### Usage Optimization (Right-Sizing)
- **VPA (Vertical Pod Autoscaler):** Analyzing historical memory/CPU usage of pods to automatically recommend or enforce correct `requests` and `limits`. Constantly requesting 4GB of RAM but only using 200MB across 1,000 pods wastes millions of dollars.
- **Descheduling / Cluster Autoscaling:** Scaling the cluster down at night. If Dev and Staging environments aren't used on weekends, scale their replicasets to 0 and let the Cluster Autoscaler remove the underlying expensive VM nodes.
- **Storage Lifecycle Policies:** Moving logs from hot S3/Blob storage to Glacier/Cold storage after 30 days.

## 4. Organizational Governance (Policy-as-Code)

You cannot manually enforce rules across 1,500 engineers. Governance must be automated.

- **Checkov, OPA (Open Policy Agent), or Kyverno:** Analyzing Terraform plans or Kubernetes manifests *before* they are applied.
  - "Does this workload run as root?" -> REJECT.
  - "Does this S3 bucket have public read access?" -> REJECT.
- **Cloud Native Policies:** AWS Service Control Policies (SCPs) and Azure Policy dynamically block or audit resources that drift from compliance.

## 5. Site Reliability Engineering (SRE) Culture

- **Error Budgets:** If your SLO says 99.9% uptime, you have an error budget of 43 minutes of downtime per month. If you burn through that budget, *all feature feature deployments stop*. The team is legally bound to work on reliability until the month resets.
- **Blameless Post-Mortems:** When the database goes down, we do not ask "Why did Bob delete the table?" We ask "Why did the system allow a standard operator portage to delete a production table without a secondary approval lock?" Human error is a system failure.
# Enterprise Scale Architecture (7 YOE)

For Senior DevOps, SRE, and Infrastructure Architecture roles, the technical conversation moves away from "How do I deploy a container?" to "How do I deploy ten thousand containers across three continents securely, reliably, and with zero downtime during catastrophic regional failures?"

This document covers the advanced architectural patterns expected of a 7 YOE engineer.

## 1. Multi-Region and Active-Active Architectures

A true enterprise architecture assumes entire cloud regions will fail. 

### Active-Passive (Disaster Recovery)
- **Concept:** Primary region serves all traffic. Secondary region is scaled down or off, maintained only via data replication.
- **RPO (Recovery Point Objective):** Determined by the database replication lag.
- **RTO (Recovery Time Objective):** Often defined in hours, as DNS needs to be updated and compute needs to scale out in the secondary region.
- **Trade-offs:** Cheaper. Higher RTO. Hard to test failovers without massive risk (the "we haven't tested DR in two years" problem).

### Active-Active (High Availability)
- **Concept:** Both regions serve traffic simultaneously. Traffic is routed geographically or via latency-based routing (e.g., Azure Front Door, AWS Route53).
- **The Challenge:** State. Databases must support multi-master replication with conflict resolution (e.g., CosmosDB, DynamoDB Global Tables, CockroachDB).
- **Trade-offs:** Very expensive. Near-zero RTO. Exquisitely complex data consistency boundaries.

## 2. Cell-Based Architecture

As systems scale massively, blast radius containment becomes the most critical engineering challenge.

- **The Problem:** If you have one massive Kubernetes cluster across all zones in `us-east-1`, a bad cluster upgrade or a rogue operator can take down your entire North American customer base.
- **The Cell Pattern:** Originally championed by AWS, a cell is a maximum-sized boundary of containment. Instead of growing a cluster to 5,000 nodes, you deploy 5 identical isolated clusters (Cells) with 1,000 nodes each. 
- **Traffic Routing:** A specialized routing layer (Cell Router) consistently maps Tenant A to Cell 1, and Tenant B to Cell 2.
- **Blast Radius:** If Cell 1 suffers a catastrophic failure, only 20% of your tenants are impacted. 

## 3. Kubernetes Multi-Tenancy & Fleet Management

Managing one Kubernetes cluster is easy. Managing hundreds of them (Fleet Management) is a senior-level requirement.

- **Hard vs. Soft Multi-Tenancy:** 
  - *Soft:* Multiple internal, trusted development teams share a cluster. Isolated via Namespaces, RBAC, and NetworkPolicies.
  - *Hard:* Untrusted, external tenants share compute. Requires sandboxed runtimes (gVisor, Kata Containers) or dedicated clusters (vcluster).
- **Fleet Management (GitOps at Scale):** You do not `kubectl apply` to 50 clusters. You use Azure Arc, Google Anthos, or Rancher combined with ArgoCD/Flux to sync a centralized Helm chart across the entire fleet based on cluster labels.

## 4. Zero-Trust Networking and Micro-segmentation

The days of the "squishy middle" (strong perimeter firewall, but everything inside the VNet can talk to each other) are over.

- **Zero Trust:** Never trust, always verify. Every service must mutually authenticate every other service, regardless of network location.
- **Service Mesh (Istio / Linkerd):** The primary vehicle for Zero Trust. It enforces automatic Mutual TLS (mTLS) between all pods in the cluster, encrypting data in transit internally and authenticating the identity of the calling service.
- **Micro-segmentation:** Network Policies map to logical workloads (e.g., "The frontend pod can only talk to the backend pod on port 8080. If it tries to reach the database pod, drop the packet").

## 5. Hub-and-Spoke and Enterprise Landing Zones

When operating at the multi-cloud or massive cloud scale, you need a governed network topology.

- **The Hub:** A centralized virtual network owned by the central Platform/Security team. It contains shared services: Firewalls (Next-Gen NVAs), Bastion hosts, central DNS resolvers, and ExpressRoute/VPN Gateways connecting to on-premise data centers.
- **The Spokes:** Individual VNets owned by decentralized application teams.
- **The Rule:** Spokes *never* route directly to the Internet or to other Spokes. All traffic routes through the Hub for Deep Packet Inspection (DPI) and policy enforcement. 

## 6. Progressive Delivery & Resilience Patterns

A senior engineer designs for failure, expecting hardware, networks, and software to fail constantly.

- **Progressive Delivery:** Beyond simple rolling updates. Using tools like Argo Rollouts or Flagger tied into Prometheus metrics to automate Canary releases. "Shift 5% of traffic to version B. If 5xx errors stay below 0.1% for 10 minutes, shift to 25%."
- **Circuit Breakers:** If an upstream dependency (like a payment gateway) is slow, do not keep sending it traffic and exhausting your own connection pools. The circuit breaker "trips," returning an immediate error to the user or falling back to a cache, giving the downstream system time to recover.
- **Chaos Engineering:** Purposefully terminating instances, blackholing network routes, and corrupting packets in production (or prod-like environments) to prove that the automatic failover mechanisms actually work.
# Content from 90_Days_Of_DevOps_eBook_By_Shu.pdf

## Page 1



***

## Page 2

Hi, I am Shubham Londhe, YouTuber - TrainWithShubham,
and an experienced Software Engineer and Technical Trainer,
passionate about DevOps and development, whose vision is to
transform everyone's career into IT, irrespective of their
background.
I have Trained more than 5000+ students to get their dream
jobs in IT.
About the Author
For DevOps and Tutorials
TWS YouTube
For DevOps and Tutorials
TWS Website


***

## Page 3

PREFACE
Introduction to DevOps
Who This Book Is For
How to Use This Book
What You Will Achieve  
In the fast-paced world of software development,
DevOps has emerged as a culture, a movement, and a
discipline that is reshaping how teams deliver and
maintain software. This book, "DevOps Daily: A No
BS Approach to Mastery," is a no-nonsense guide
that takes you on a 90–day journey towards DevOps
excellence. Forget filler content and fluff; this
is all about real-world, practical information
that you can apply from Day 1. 


***

## Page 4

Introduction to DevOps
DevOps is not just a job title or a set of tools; it's a
culture that emphasizes the collaboration between development
and operations teams. Its primary aim is to break down the
silos that traditionally existed between these two teams,
thereby increasing efficiency, reducing errors, and improving
product quality. DevOps incorporates everything from coding and
source control to build processes, deployment, and ongoing
maintenance. 
Who This Book Is For 
This book is for anyone who wishes to dive into the world of
DevOps—whether you're a student, a seasoned developer, an
operations specialist, or even a manager overseeing DevOps
transformation. It doesn't matter if you have zero DevOps
experience or if you're looking to refine your skills; the 100-
day plan is designed to be flexible, comprehensive, and
practical. 
PREFACE


***

## Page 5

How to Use This Book 
"DevOps Daily" is structured as a 90-day roadmap with each
"day" or chapter designed to cover a specific topic, tool, or
technique in detail. Here’s how you can make the most of it:
 
Sequential Learning: While the book is designed for a wide
array of audiences, the sequential nature of the chapters
ensures that you build your knowledge in a structured
manner. 
1.
Daily Practice: Each chapter includes exercises and mini-
projects to solidify your understanding. 
2.
Review and Reflect: End-of-week summaries and reviews ensure
you've grasped the essential points. 
3.
Resources: Make use of the appendices for a list of tools,
glossary, and additional reading material. 
4.
PREFACE


***

## Page 6

What You Will Achieve 
By the end of this 90-day journey, you will: 
Understand the Core Principles: Develop a deep
understanding of what DevOps is, why it's important, and how
to implement it. 
1.
Master the Tools: From Git to Docker to Kubernetes, you'll
become proficient in the tools that power the DevOps
ecosystem. 
2.
Develop Practical Skills: Through mini-projects, you'll
apply what you've learned in real-world situations. 
3.
Adopt Best Practices: Learn the industry standards and
guidelines for various DevOps processes and pipelines. 
4.
Be Future-Ready: Equip yourself with the knowledge of
emerging trends and how to adapt to them. 
5.
PREFACE


***

## Page 7

Before The Turnaround: When
NexusCorp Was a Mess 
NexusCorp's office used to be a stressful place. Imagine a
kitchen where the stove is on fire, the sink is overflowing,
and no one is talking to each other—that was NexusCorp. 
Sarah, a new coder, kept getting error messages on her
computer. It was like her work hit a brick wall, over and over.
Next to her sat Mark, who was trying to fix another problem
with the company's computers. Even though they were working on
the same project, they never actually talked to each other. 
Upstairs, Emily, the tech boss, looked at customer complaints
that kept piling up. "Our system is down again," one read. She
sighed. A poster on her wall said, "Teamwork Makes the Dream
Work," but there was hardly any teamwork to speak of. 
Raj, the guy in charge of the whole engineering team, was super
stressed. He was like a chef trying to make a dish but getting
handed the wrong ingredients from everyone. 
Everyone was busy but nothing seemed to work right. Projects
were late, customers were unhappy, and the workers were
stressed out. It was like a car stuck in the mud, wheels
spinning but going nowhere. 
Everybody knew something had to change, and fast. They needed a
miracle. That miracle would soon arrive in the form of Arya and
her 100-day plan to change the way NexusCorp did things, from
top to bottom. 
So, as you read this book, remember how messed up things were
at the start. Because you can't appreciate the solution until
you really understand the problem. And boy, did NexusCorp have
problems! But better days were just around the corner. 
1


***

## Page 8

PART 1 
The Fundamentals 
Days 1-20 
Previously on...
Before we step into the world of DevOps transformation at NexusCorp,
you need to grasp the core principles that will be your guiding light. In
Part I, we explore the essentials of DevOps—what it is, why it matters,
and how it evolved. 
2


***

## Page 9

Day 1-3: What is DevOps? 
History and Evolution 
DevOps Culture 
The DevOps Lifecycle 
Understand where DevOps comes from and how it has evolved over time.
Exercise: Research a case study about a company that failed due to the lack of
DevOps principles. Write down your observations. 
What makes DevOps culture special? How does it differ from traditional IT
culture?
Exercise: List the DevOps cultural principles that you feel would have helped
prevent NexusCorp's initial problems. 
Get familiar with the cycle of DevOps from coding to deployment and
monitoring. 
Mini-Project: Write a blog post summarizing your
understanding of what DevOps is, incorporating what
you've learned about its history, culture, and
lifecycle. Share it with a colleague or friend and
ask for feedback. 
RESOURCES AND GLOSSARY
Questions to Open Up Minds: 
What was the most shocking aspect of NexusCorp's
initial state to you? 
1.
Why do you think DevOps could be a solution to
NexusCorp's problems? 
2.
How can DevOps be customized to fit different
organizational needs? 
3.
Start with a DevOps Roadmap: YouTube Video
How Netflix Became A Master of DevOps? An
Exclusive Case Study: Read More 
3
Part I: The Fundamentals (Days 1-20)
Shubham Londhe


***

## Page 10

Now that we've established the critical role that Linux plays in the world of
DevOps and in the IT industry at large, it's time to prepare for a deeper dive.
You may be wondering, why dedicate an entire section to Linux in a book
about DevOps? The answer is simple: Mastery over Linux can significantly
elevate your DevOps skills. Linux offers you the flexibility, control, and power
that are essential for managing complex infrastructures, automating tasks,
and much more. 
This next section offers you a 7-day learning plan designed to take you from
a complete beginner to a confident Linux user. We've broken down the
essential skills into manageable, bite-sized chunks. By the end of this, you'll
not only understand the Linux operating system but also be prepared to take
on more advanced DevOps topics. 
This book is committed to a learning-by-doing approach. Each day's lesson
comes with practical exercises and mini-projects that encourage you to get
your hands dirty. It's one thing to read about Linux commands; it's another to
actually execute them. 
Transition into Linux 
Preparing for Your Linux Journey 
Before we move further into the DevOps transformation at NexusCorp, it's
crucial to lay the groundwork with a solid understanding of Linux. If DevOps
is the engine that drives continuous integration and delivery, Linux is the fuel
that powers that engine. Or, it powers just about everything. 
Linux is ubiquitous. It's the backbone of vast cloud infrastructures and the
cornerstone of countless data centers. Government organizations rely on
Linux for its robust security features. Space agencies use Linux to interface
with complex systems on Earth and beyond. Even in cybersecurity, Linux
stands as a titan for its versatility and robustness. Financial institutions,
healthcare systems, telecom industries—the list goes on, and I could keep
naming sectors that leverage Linux for its unparalleled capabilities. 
What to Expect 
Hands-On Learning 
4
Shubham Londhe
Part I: The Fundamentals (Days 1-20)


***

## Page 11

❖ Brief history of Linux and its variants (distros). 
❖ Installing Linux on your system through a Virtual Machine or dual boot. 
❖ cd, ls, pwd and other commands to traverse directories. 
❖ File types and structure. 
Why: Before you start, you need to understand what you're getting into and
have a system to practice on. 
Why: The Linux filesystem is the foundation of your Linux journey.
Understanding it is like knowing how to read a map. 
DAY 4
Introduction to Linux and Setting Up 
Navigating the Filesystem
Brief History of Linux and its Variants (Distros) 
Installing Linux on your system 
Depth: Learn about the evolution of Linux, starting from UNIX. Discuss key
milestones such as the creation of GNU, the Linux Kernel by Linus Torvalds, and
the rise of distros like Ubuntu, Fedora, and CentOS. 
Breadth: Understand the ecosystem of Linux distros, categorized by use-case:
desktop (Ubuntu, Mint), server (CentOS, Debian), and specialized distros (Kali
Linux for cybersecurity, Raspbian for Raspberry Pi). 
Depth: Go through a step-by-step guide for installing Linux through a Virtual
Machine using software like VirtualBox or VMware. Alternatively, discuss how
to set up a dual boot with Windows. 
Breadth: Cover the pros and cons of using a VM vs dual boot, and briefly
discuss cloud-based Linux solutions. 
5
Part I: Introduction to Linux and Setting Up  (Day 4)
Shubham Londhe


***

## Page 12

❖ Install a Linux distro on your system either through a VM or by setting up a dual
boot.
❖ Write down the steps you took during the installation and any challenges you
faced. 
Practical Exercise 
Navigating the Filesystem 
Depth: Understand directory structure, how to list files (ls), change directories
(cd), and display the present working directory (pwd). 
Breadth: Differentiate between absolute and relative paths and understand
special directories like ~ (home), . (current), and .. (parent). 
❖ Navigate to your home directory and create a new directory called Day1. 
❖ Inside Day1, create a text file named intro.txt and write "My first day 
learning Linux" in it. 
❖ Use commands to find out which directory you're currently in and list the 
contents of the directory. 
Practical Exercise 
 Cheat Sheet: cheat.sh for Linux commands. 
In-depth Reading: The Linux Kernel.
Handwritten Commands: Kunal Kushwaha notes.
Distro: A variant of Linux, bundled with software
packages tailored for specific use cases. 
Absolute Path: The full path to a directory or
file. 
Relative Path: The path to a directory or file
relative to the current directory. 
RESOURCES AND GLOSSARY
6
Shubham Londhe
Part I: Introduction to Linux and Setting Up  (Day 4)


***

## Page 13

❖ touch, mkdir, cp, mv, rm. 
❖ Manipulating files and directories. 
❖ cat, echo, nano, vi. 
❖ Reading and editing files. 
Why: File operations are your basic verbs in the Linux language; you need
to know them to do almost anything. 
Why: Whether it's config files or scripts, text manipulation is a daily
task on Linux. 
DAY 5
File Operations 
Basic Text Manipulation 
File Operations: touch, mkdir, cp, mv, rm 
Depth: Delve into each command, explaining its function, flags, and uses. For
instance, cp can copy files but also directories with the -r flag. Learn how to
use mv not just to move files but to rename them. 
Breadth: Discuss the common patterns where these commands come
together in everyday use. For example, creating a directory (mkdir) and
immediately copying some files (cp) into it. 
❖ Create a directory called Day2Files. Inside, generate three empty files named
file1.txt, file2.txt, and file3.txt using touch. 
❖ Copy file1.txt to a new directory you create named Day2FilesBackup. 
❖ Rename file3.txt to file3_renamed.txt. 
❖ Delete file2.txt. 
Practical Exercise 
7
Part I: File Operations & Basic Text Manipulation (Day 5)
Shubham Londhe


***

## Page 14

Basic Text Manipulation: cat, echo, nano, vi 
Depth: Go over the basics of each text manipulation tool. Show how cat can
not just display a file but concatenate multiple. Explain how echo can be used
to append text to files or print variables. 
Breadth: Introduce nano and vi, two text editors, mentioning that vi is
generally available on all systems by default, whereas nano is more beginner-
friendly. 
❖ Use echo to add the text "Linux is great" to a file named opinion.txt. 
❖ Use cat to display the contents of opinion.txt. 
❖ Open opinion.txt with nano and vi, make some changes and save them. 
Practical Exercise 
Vim Cheat Sheet: For those wanting to master vi,
this Vim Cheat Sheet is an invaluable resource. 
Flags: Additional options that can be added to
commands to alter their behavior. 
Concatenate: The action of linking things together
in a chain or series, often used in the context of
files and strings in Linux. 
Text Editor: Software used for editing plain text
files. 
RESOURCES AND GLOSSARY
8
Part I: File Operations & Basic Text Manipulation (Day 5)
Shubham Londhe


***

## Page 15

❖ Understanding User Roles, Groups, and Permissions.
❖ chmod, chown.
❖ Special Permissions: SUID, SGID, and Sticky Bit 
Why: Security and permissions are critical for managing a stable and secure
system, an essential skill for DevOps. 
DAY 6
Permissions and Ownership 
Understanding User Roles, Groups, and Permissions 
chmod: Changing File and Directory Permissions 
Depth: Introduce the concept of users, groups, and the Linux permission
model. Learn about the three types of permissions: read (r), write (w), and
execute (x), and how they map to files and directories. 
Breadth: Discuss the significance of the root user and how permissions can
affect system stability and security. Understand permission groups: user,
group, and others. 
Depth: Explain how to use chmod to change permissions in both symbolic
(e.g., u+x) and octal formats (e.g., 755). Discuss the implications of setting
permissions too loosely or too strictly.  
Breadth: Provide examples that show real-world scenarios where chmod
would be applied. 
❖ Create a file called private.txt. Remove all permissions for group and others. 
❖ Create a directory called shared_folder. Give read and execute permissions 
to the group and others. 
❖ Change permissions of private.txt to be fully open, then restrict it again to 
be read-only for the user. 
Practical Exercise 
9
Shubham Londhe
Part I: Permissions and Ownership (Day 6)


***

## Page 16

chown: Changing File and Directory Ownership 
Special Permissions: SUID, SGID, and Sticky Bit 
Depth: Dive into how chown can change the user and group ownership of
files and directories. Explain flags like -R for recursive ownership change. 
Breadth: Discuss how chown relates to system administration tasks and the
precautions to take while using it. 
Depth: Understand what each special permission does. SUID changes the
user identity upon the execution of a file, SGID changes the group identity,
and the Sticky Bit protects the deletion of files. 
Breadth: Explain where and when to use these special permissions. Discuss
their implications in shared environments and why they can be both useful
and potentially dangerous. 
❖ Create a file named ownership.txt. Use chown to change its ownership to another
user on your system (you may need superuser privileges for this). 
❖ Create a directory named ownership_folder. Change its group ownership. 
Practical Exercise 
❖ Create a directory called sticky_folder. Set the Sticky Bit on this folder and
verify the permissions. 
❖ Create a script called special_script.sh. Set it with SUID and execute the script
as a different user. Observe the behavior. 
❖ Create a directory and set it with SGID. Create a file in that directory and
observe the group ownership. 
Practical Exercise 
10
Part I: Permissions and Ownership (Day 6)
Shubham Londhe


***

## Page 17

chmod Calculator: chmod Calculator to understand
how different permission settings affect files and
directories. 
chmod Command Guide: This command guide offers
explanations and examples to help you get more
comfortable with chmod. 
Root User: The superuser with the highest level of
privileges. 
User: A Linux account with its own set of
permissions. 
Group: A collection of users that share
permissions. 
SUID: Set User ID upon execution. 
SGID: Set Group ID upon execution. 
Sticky Bit: Protects the deletion of files in a
directory. 
Octal Format: A numeral system for setting
permissions in Linux. 
Symbolic Format: A letter-based system for setting
permissions in Linux. 
Read (r): Permission to read a file or directory. 
Write (w): Permission to modify a file or
directory. 
Execute (x): Permission to execute a file or access
a directory. 
RESOURCES AND GLOSSARY
11
Part I: Permissions and Ownership (Day 6)
Shubham Londhe


***

## Page 18

❖ ps, top, kill, nice, and other commands for process monitoring and control 
Why: Understanding how to manage processes is crucial for system
optimization and troubleshooting. 
DAY 7
Process Management 
Understanding Processes and Threads 
ps: Viewing Active Processes 
top: Real-time Process Monitoring 
Depth: Introduce what a process is and how it differs from a program.
Discuss threads and how they relate to processes. 
Breadth: Explain the process lifecycle and states (running, sleeping,
terminated, etc.). Understand how processes can spawn child processes. 
Depth: Dive deep into the ps command. Explain its various options like -e, -f,
and -u that provide extensive information about all the running processes. 
Breadth: Illustrate how ps can be used in real-world troubleshooting
scenarios. 
Depth: Describe what top displays, including CPU usage, memory, and other
process-level statistics. 
Breadth: Explain how top is useful for system administrators and DevOps
engineers for real-time monitoring. 
❖ se ps -e to list all processes and identify their Process IDs (PIDs). 
❖ Use ps -u [username] to see all processes started by a particular user. 
Practical Exercise 
12
Part I: Process Management (Day 7)
Shubham Londhe


***

## Page 19

❖ Open top and identify the top 3 CPU-consuming processes. 
❖ Use the h key in top to display a list of commands you can use within top. 
Practical Exercise 
❖ Start a long-running command and find its PID. Use kill to terminate it. 
❖ Use nice to start a new process with a lower priority, then observe its CPU 
utilization compared to other tasks. 
Practical Exercise 
kill and nice: Managing Process Execution 
Depth: Understand the kill command and its signals (-9, -15, etc.). Learn how
nice can adjust a task's priority. 
Breadth: Discuss scenarios where killing a process is necessary and how
changing process priority can optimize system performance. 
Linux Performance Monitoring: Monitor Linux
Performance on TecMint. 
Red Hat Monitoring and Automation: Red Hat
Enterprise Linux 6 Deployment Guide enterprise-
level monitoring and automation. 
Process: An instance of a running program. 
Thread: The smallest unit of a CPU's utilization,
subordinate to a process. 
PID: Process ID, a unique identifier for each
process. 
RESOURCES AND GLOSSARY
13
Part I: Process Management (Day 7)
Shubham Londhe


***

## Page 20

❖ apt, yum
❖ Installing, updating, and removing software 
❖ Update vs. Upgrade 
Why: Managing software is a routine part of system administration, and
understanding it rounds off your basic Linux toolkit. 
DAY 8
Package Management and Software Installation 
Introduction to Package Managers: apt and yum 
apt vs yum 
Depth: Explain what a package manager is and its role in a Linux system.
Introduce apt (Debian-based) and yum (RPM-based) as two of the most
commonly used package managers. 
Breadth: Discuss why package managers are useful for not just installing
software, but also for handling dependencies and updates. 
Depth: Describe the differences between apt and yum, focusing on syntax,
configuration files, and the underlying package formats (deb vs rpm). 
Breadth: Offer scenarios where one might be preferable over the other,
depending on the Linux distribution and specific requirements. 
❖ Use apt or yum to install a new package. 
❖ List all installed packages using apt list --installed or yum list installed. 
❖ Update package lists using apt update or yum update. 
❖ Upgrade a specific package using apt upgrade [package_name] or yum 
upgrade [package_name]. 
Practical Exercise 
Practical Exercise 
14
Part I: Package Management and Software Installation  (Day 8)
Shubham Londhe


***

## Page 21

❖ Perform an 'update' and then an 'upgrade' on your system. 
❖ Check the logs to verify the updates and upgrades. 
Practical Exercise 
Update vs. Upgrade 
Depth: Differentiate between 'update' and 'upgrade'. An 'update' refreshes
the package lists, while an 'upgrade' actually installs new versions of
packages. 
Breadth: Discuss the importance of keeping a system up-to-date and the
potential risks involved in upgrading packages. 
Package Managers: Tecmint's Guide on Linux Package
Managers. 
Package Manager: A utility to manage software
packages on Linux. 
apt: Advanced Package Tool, used in Debian and
Ubuntu. 
yum: Yellowdog Updater, Modified, used in Red Hat
and CentOS. 
Dependencies: Additional packages required by a
software package. 
Update: Refreshing the package list. 
Upgrade: Installing newer versions of installed
packages. 
RESOURCES AND GLOSSARY
15
Shubham Londhe
Part I: Package Management and Software Installation  (Day 8)


***

## Page 22

❖ ping, ifconfig, netstat 
❖ Basic network troubleshooting and configuration
❖ grep, awk, sed 
Why: Networking is fundamental to the interconnected world of DevOps. 
Why: These tools are extremely powerful for text manipulation, a common
task in Linux. 
DAY 9
Networking Basics 
Text Processing Tools 
Networking Basics: ping, ifconfig, netstat 
Depth: Introduce the role of networking in Linux and DevOps. Explain what
each command (ping, ifconfig, netstat) does, and how they can be used for
basic troubleshooting and network configuration. 
Breadth: Discuss how network knowledge is essential for understanding the
architecture of large systems, facilitating better communication and data flow
between servers. 
❖ Use ping to check connectivity to a domain. 
❖ Use ifconfig to display network configurations. 
❖ Use netstat to list all network connections. 
Practical Exercise 
16
Shubham Londhe
Part I: Networking Basics & Text Processing Tools  (Day 9)


***

## Page 23

❖ Use grep to search for a specific string in a text file. 
❖ Use awk to process a CSV file and extract specific fields. 
❖ Use sed to find and replace text in a file. 
Practical Exercise 
Text Processing Tools: grep, awk, sed 
Depth: Dive into text processing tools like grep, awk, and sed. Explain what
each tool is used for and give examples of how they can make text
manipulation much more efficient. 
Breadth: Discuss the flexibility these tools offer, and how they are often used
together to perform complex text processing tasks efficiently. 
Linux Networking: Linux Networking Commands.
Understanding sed and awk: What is sed & awk? 
ping: A command-line utility used to test the
reachability of a host. 
ifconfig: A command-line utility for displaying and
configuring network interfaces. 
netstat: A command-line utility that prints network
connections, routing tables, and other network-
related information. 
grep: A text-processing utility for searching lines
in text. 
awk: A text-processing utility for scanning and
parsing each line in a text file based on a
particular pattern. 
sed: A stream editor for filtering and transforming
text. 
RESOURCES AND GLOSSARY
17
Part I: Networking Basics & Text Processing Tools (Day 9)
Shubham Londhe


***

## Page 24

❖ Writing your first Bash script 
❖ Variables, loops, and conditionals
cron and at for automated task scheduling 
Why: Automation is a big part of Linux and DevOps, and basic scripting
helps you automate tasks. 
Why: Automation includes not just scripting but also scheduling tasks to
run unattended. 
DAY 10
Basic Shell Scripting 
Task Scheduling
Basic Shell Scripting: Writing Your First Bash Script 
Task Scheduling: cron and at 
Depth: Start with the importance of scripting in automation and introduce
Bash as a commonly used shell for scripting in Linux. Discuss syntax, variables,
loops, and conditionals. 
Breadth: Briefly touch upon other shell scripting languages and their use
cases, but focus on Bash for its ubiquity and ease of use for beginners. 
Depth: Discuss the need for task scheduling in a typical DevOps workflow. Go
through the basics of cron and at commands for task scheduling. 
Breadth: Highlight how scheduling tasks can help in automating backups,
system maintenance, and other repetitive tasks. 
❖ Write a basic Bash script that prints "Hello, World!". 
❖ Modify that script to use a variable for the greeting. 
❖ Write a Bash script that loops through numbers 1 to 10 and prints them. 
❖ Create a Bash script that checks if a number is even or odd using conditionals. 
Practical Exercise 
18
Part I: Basic Shell Scripting & Task Scheduling (Day 10)
Shubham Londhe


***

## Page 25

❖ Schedule a Bash script to run every minute using cron. 
❖ Use at to run a script at a specific time in the future. 
❖ Create a cron job that runs a script every day at a specific time. 
❖ Experiment with scheduling different types of tasks, like sending emails or 
running system checks. 
Practical Exercise 
A Beginner Guide To Cron Jobs.
Crontab.guru.
Video Tutorial: Linux Shell Scripting Playlist on
YouTube.
JSON Processing with jq: jq is a command-line JSON
processor. It is used to parse, extract, transform,
and generate JSON data. For more details, visit
jq's official site. 
Bash Cheat Sheet: For quick references and tips,
visit devhints. 
Quick Bash Guide: For a rapid tour of Bash
scripting, check Learn X in Y minutes. 
RESOURCES 
19
Part I: Basic Shell Scripting & Task Scheduling (Day 10)
Shubham Londhe


***

## Page 26

❖ Why: A Pomodoro timer can help you manage your
time more efficiently, which is a crucial skill in
any work environment, including DevOps. This
project will also give you practical experience
with Bash scripting.
❖ Details: Create a Pomodoro timer right within
your terminal to keep you focused and efficient.
❖ Why: his 7-day challenge can significantly
enhance your Bash scripting skills. Each day
introduces a new challenge, making the learning
curve smooth yet comprehensive.
❖ Details: The challenge covers a range of topics
from basic to advanced, ensuring that you get a
well-rounded understanding of Bash scripting. 
Pomodoro Timer for Terminal on dev.to
BashBlaze on GitHub
Fun Project: Pomodoro Timer for Terminal
Challenge: BashBlaze - 7 Days of Bash
Scripting 
Resource
Resource
Supplementary Exercises and Challenges 
20
Part I: Basic Shell Scripting & Task Scheduling (Day 10)
Shubham Londhe


***

## Page 27

❖ Understanding the Linux Filesystem Hierarchy (/etc, /var, /usr, etc.) 
❖ Disk Partitioning. 
❖ Filesystem Management (df, du, fdisk, mkfs) 
OPTIONAL DAY 11
OPTIONAL DAY FOR FURTHER LEARNING
Filesystem Hierarchy and Disk Management 
❖ Navigate through different directories and identify their purposes. 
❖ Practice disk partitioning on a virtual machine. 
❖ Monitor disk usage with df and du. 
Exercise 
Why: A deep understanding of the filesystem hierarchy and disk management
is crucial for anyone responsible for maintaining and optimizing a Linux
system, especially in a DevOps context. 
21
Part I: Filesystem Hierarchy and Disk Management (Day 11)
Shubham Londhe


***

## Page 28

❖ System Logs (/var/log) 
❖ syslog and rsyslog. 
❖ Monitoring Tools (htop, iostat, vmstat) 
OPTIONAL DAY 12
OPTIONAL DAY FOR FURTHER LEARNING
Logs and Monitoring 
❖ Browse through the logs in /var/log and interpret common entries. 
❖ Configure rsyslog to handle custom logging.
❖ Use monitoring tools to identify system bottlenecks. 
Exercise 
Why: Monitoring and logs are critical for diagnosing issues, optimizing
performance, and maintaining the security of your systems. These skills are
especially important for system administrators and DevOps professionals. 
22
Part I: Logs and Monitoring (Day 12)
Shubham Londhe


***

## Page 29

23
PART 2 
The Journey Is Far
from Over 
What's Next?
Up next, we'll delve into the Version Control System, another cornerstone
in the DevOps landscape. But before that, make sure you've got a good
handle on Linux. After all, a well-constructed building needs a solid
foundation. 
Get Your Hands Dirty!
As the saying goes, "The best way to learn is by doing." Don't
hesitate to dive into complex tasks or tackle challenging
problems. 


***

## Page 30

The Behind-the-Scenes Magic of Making Apps 
1. The Software Development Life Cycle (SDLC) 
2. Version Control Systems (VCS) 
3. Collaborative Culture 
In the vastest world of software development, DevOps engineers wear a unique
crown. While we are not typically the ones writing application code, our role is
paramount in ensuring that the software delivery pipeline is seamless, efficient,
and agile. Understanding how developers work and the intricacies of the Software
Development Lifecycle (SDLC) is extremely important for any seasoned DevOps
engineer. 
At its core, SDLC is a structured process employed to develop software. It
consists of phases: 
Requirement Gathering: This is the phase where stakeholders
communicate their needs and developers assess the feasibility. 
Design: Based on the requirements, architects and developers create
system and software designs. 
Implementation (Coding): Developers translate designs into code. 
Testing: The software undergoes rigorous testing to ensure it meets
specified requirements and is free from defects. 
Deployment: If testing is successful, the software is deployed to
production. 
Maintenance: Post-deployment, software needs regular updates and
fixes. As a DevOps engineer, you'll work closely with teams across all these
phases, particularly from implementation to deployment. 
When multiple developers collaborate on a project, keeping track of changes
becomes vital. Enter Version Control Systems like Git. These tools allow
developers to track modifications, branch out to develop features in isolation,
and merge changes back. As a DevOps engineer, you'll automate many of
these processes and ensure that code changes seamlessly move through
development, testing, and production environments. 
Beyond tools and practices, it's essential to understand that DevOps is also
about fostering a culture. It's about collaboration between development,
operations, and even business teams. Regular communication, feedback loops,
and shared responsibilities are foundational elements. As a bridge between
teams, a DevOps engineer often plays a role in nurturing this culture. 
24
Part II: The Journey Is Far from Over 
Shubham Londhe


***

## Page 31

DAY 13
❖ Explanation.
❖ Types of VCS.
Why: Version control systems are a vital part of modern software
development. They allow teams to manage changes to code over time, enabling
collaboration and rollback capabilities. 
Introduction to Version Control System 
Introduction to Version Control System: Explanation
Early software development was chaotic. Developers maintained different
versions of code by copying and renaming files: 
Version control systems are a vital part of modern software development.
They allow teams to manage changes to code over time, enabling
collaboration and rollback capabilities. However, the very concept of version
control has evolved significantly from early approaches. This story traces that
evolution and how version control systems work today. 
Like above
While this worked for solo developers, it quickly broke down for teams.
Developers would overwrite each other's changes, leading to lost work and
bugs. 
The first version of control systems emerged in the 1970s and 1980s. These
centralized systems stored all code in a central repository. Developers would
pull the latest version, make changes locally, and push those changes back. 
While this brought some order, issues remained. If the central repository went
down, no work could be done. And changes from multiple developers could
conflict when pushing. 
Each developer has a full copy of the repository history. Changes are made
on local branches before being merged into the central repo. If the central
repo fails, any local copy can be restored, and developers can work
independently, merging their changes when ready. 
25
Part II: Introduction to Version Control System (Day 13)
Shubham Londhe


***

## Page 32

Today's version control provides: 
Types of VCS: 
In short, the story of version control is the story of code itself - constantly
evolving and improving to enable human creativity at scale. 
Local Version Control Systems (LVCS): These are simple databases that
maintain changes in files on a local system. They're essentially the
ancestors of modern VCS, best suited for solo projects. 
Centralized Version Control Systems (CVCS): Platforms like SVN fall
under this category. Here, a single server stores all the versions of a file,
while various clients fetch them from there. This structure enables
collaboration but can become a single point of failure. 
Distributed Version Control Systems (DVCS): Git, Mercurial, and the
like belong to this category. Instead of a single centralized repository,
every developer's working copy of the codebase is also a repository that
can contain the full history of all changes. This enhances collaboration,
provides redundancy, and allows for offline work. 
While early approaches were chaotic and clumsy, modern version control
systems enable teams to collaborate effectively and build software swiftly and
reliably. The evolution of version control mirrors the evolution of software
development itself - from a solo endeavor to a team sport. 
❖ A complete history of all changes 
❖ Branching and merging capabilities 
❖ Traceability to identify bugs and fix issues 
❖ Rollback options to restore previous versions 
26
Part II: Introduction to Version Control System (Day 13)
Shubham Londhe


***

## Page 33

Benefits: 
Collaboration: Multiple developers can work on
a project without stepping on each other's
toes. 
1.
History: You can travel back in time, review
changes, and understand the evolution of a
project. 
2.
Backup: Every copy in DVCS is a full-fledged
repository, reducing risks associated with
failures. 
3.
Branching and Merging: Facilitates parallel
development and seamless integration. 
4.
Accountability: With a VCS, you know who made
what change and when. 
5.
❖ Blog Writing: Share your newfound knowledge with the world! Draft a blog post
elucidating the differences between centralized and distributed version control.
Discuss their pros, cons, and ideal use cases. 
❖ Analyze a Project: Choose any open-source project on platforms like GitHub or
GitLab. Explore its commit history, branches, and merges. Make a note of patterns
you observe and any interesting or complex merges you come across. 
❖ What issues did early version control systems have that distributed systems aimed
to solve? 
❖ What advantages does branching provide in version control systems? 
❖ What benefits does having a complete history of changes offer during 
software development? 
Practical Exercise 
Version control concepts and best practices.
RESOURCES 
27
Part II: Introduction to Version Control System (Day 13)
Shubham Londhe


***

## Page 34

BEFORE DAY 14
❖ Myth 1: Git and GitHub are the same things.
❖ Myth 2: Git is only for developers.
❖ Myth 3: Using GitHub means my code is open source.
❖ Difference between Git and GitHub
❖ Why is this distinction important? 
❖ Debunking Myths & Some Key Points
❖ Myth 1: Git and GitHub are the same thing.
❖ Myth 2: Git is only for developers.
❖ Myth 3: Using GitHub means my code is open source.
❖ Difference between Git and GitHub:
❖ Why is this distinction important?  
DEBUNKING MYTHS & SOME KEY POINTS 
❖ Fact: Git is a version control system, a tool
that tracks changes in source code during software
development. GitHub, on the other hand, is a
cloud-based platform built around the Git tool.
GitHub provides a space for developers to host and
share their code, collaborate on projects, and
streamline version control. 
❖ Fact: While Git is primarily used by
developers, its applications extend beyond coding.
Writers, designers, and professionals in various
domains use Git for version control of documents,
images, and other files. It's a versatile tool for
anyone looking to track changes and collaborate. 
❖ Fact: GitHub does champion open-source
collaboration, but it also allows private
repositories where your code can remain hidden
from the public eye. 
Myth 1: Git and GitHub are the same thing.
Myth 2: Git is only for developers.
Myth 3: Using GitHub means my code is open source.
28
Part II: Debunking Myths & some key points (Before Day 14)
Shubham Londhe


***

## Page 35

Nature: Git is a tool, while GitHub is a service. 
Functionality: Git provides the mechanism to track
changes in the source code, whereas GitHub
provides a hosting platform to manage and report
on these changes. 
Access: You can use Git on your local machine
without an internet connection. In contrast,
GitHub (unless you're using the Enterprise
version) requires an internet connection to push
to or pull from repositories. 
Independence: Git can exist without GitHub, but
GitHub relies on Git for its primary
functionality. 
Difference between Git and GitHub: 
Why is this distinction important? 
Understanding the difference between Git and GitHub is crucial for
several reasons. Firstly, it helps you select the right tools for your project. If
all you need is version control, Git suffices. But if you're looking for
collaboration, integrated issue tracking, and a platform for showcasing
your projects, GitHub comes into play. 
Additionally, many other platforms, like GitLab and Bitbucket, also utilize
Git for version control but provide different features and interfaces. Being
clear about what Git is (and isn't) allows you to make informed choices
about the platforms you choose to work with. 
29
Part II: Debunking Myths & some key points (Before Day 14)
Shubham Londhe


***

## Page 36

DAY 14
❖ Configuring Git.
❖ Basic Commands.
Why: Version control systems are a vital part of modern software
development. They allow teams to manage changes to code over time, enabling
collaboration and rollback capabilities. 
Setting Up and Basic Commands 
Configuring Git: 
Basic Commands: 
Before diving into commands, ensure you've set up Git with your personal
configurations. This helps in identifying who is making changes, especially
when collaborating. 
1. git init: Initializes a new Git repository and starts tracking an existing
directory. 
2. git clone: Clone (or download) a repository from an existing URL. 
3. git add: Adds changes in the working directory to the staging area. 
4. git commit: Captures the state of your repository's tracked files and
prepares them to push to a remote repository. 
git status: Displays the status of changes as untracked, modified, or
staged. 
30
Part II: Setting Up and Basic Commands (Day 14)
Shubham Londhe


***

## Page 37

❖ Create a new directory named my_git_project and navigate into it. 
❖ Initialize it as a Git repository. 
❖ Create a file named readme.md. 
❖ Write a brief introduction about yourself in this file. 
❖ Add and commit this file to your repository. 
❖ Create a new file notes.txt in my_git_project. 
❖ Add a few lines about what you learned from the YouTube video and save it. 
❖ Check the status of your Git repository. 
❖ Stage the notes.txt file and then check the status again. 
❖ Commit the file with an appropriate message. 
After doing the above exercises, write a brief blog post or journal entry detailing
your experience. Share what you've learned, what was challenging, and what you're
looking forward to learning next in Git. 
1. Initialize and Commit: 
3. Staging Area Workflow: 
Practical Exercise
❖ Clone a public repository from GitHub that you find interesting. 
❖ Explore its contents, check the commit history, and examine a few commit
messages. 
2. Clone and Explore: 
BONUS
Download Git: git-scm.com/downloads
Quick Class on Git & GitHub: YouTube Video
RESOURCES AND GLOSSARY
31
Part II: Setting Up and Basic Commands (Day 14)
Shubham Londhe


***

## Page 38

DAY 15
❖ Remote Repositories.
❖ Branching.
Remote Repositories, Branching, and Branching Strategies 
Remote Repositories: 
Branching: 
Basic Commands: 
Basic Commands: 
Remote repositories allow you to collaborate with others and keep a
backup of your local repository on a remote server. Platforms like GitHub,
GitLab, and Bitbucket offer hosting for remote repositories. 
Branching in Git is a powerful feature that allows developers to work on
different features, fixes, or experiments concurrently without affecting the
main codebase. 
git remote: Used to view remote repositories connected to your local
repository. 
git branch: Lists all branches in the repository. The active branch is
indicated with an asterisk (*). 
git push: Pushes changes from the local repository to a remote repository. 
git checkout: Switches to a different branch. Combined with -b, it can
create a new branch and switch to it. 
git pull: Fetches changes from a remote repository and merges them into
the local repository. 
git fetch: Retrieves changes from a remote repository but doesn't merge
them. 
git merge: Merges changes from one branch into another. 
32
Part II: Remote Repositories, Branching, and Branching Strategies (Day 15)
Shubham Londhe


***

## Page 39

❖ Fork a public repository on GitHub. 
❖ Clone your fork to your local machine. 
❖ Make a change in a file, add, and commit it. 
❖ Push the change to your fork on GitHub. 
❖ On the feature-x branch, make some changes to a file, add, and commit. 
❖ Switch to the main branch and make changes to the same file, then add and commit. 
❖ Try merging feature-x into main. Handle any merge conflicts that arise. 
Organize a group activity with friends or classmates. Each member should clone the
same repository, create a feature branch, make changes, and then attempt to merge
them into the main codebase. Discuss merge conflicts and how to resolve them. 
1. Pushing to a Remote:  
3. Simulating Collaboration: 
Practical Exercise
❖ In the previously cloned repository, create a new branch named feature-x. 
❖ Switch between main (or master) and feature-x multiple times to get a feel for it. 
2. Branch Creation and Switching: 
BONUS
Git Branching Strategies: GitKraken's Guide to Best
Practices.
RESOURCES 
❖ Research a branching strategy from the GitKraken guide. 
❖ Implement the chosen strategy in a new repository, simulating a workflow with
multiple features and releases. 
4. Experiment with Different Branching Strategies: 
33
Part II: Remote Repositories, Branching, and Branching Strategies (Day 15)
Shubham Londhe


***

## Page 40

DAY 16
❖ Merging.
❖ Handling Conflicts.
❖ Why is Understanding Merging and Conflict Resolution Essential?
Merging and Handling Conflicts 
Merging:
Handling Conflicts: 
Basic Commands: 
Commands: 
In Git, merging is the process of integrating changes from one branch into
another. It's a primary way of combining the separate lines of
development. When you're done with a feature or fix in a branch, you'll
merge it into your main branch to roll out the change. 
Sometimes, when you attempt to merge, Git can't automatically combine
the changes because both branches have edited the same line of a file
differently. This results in a merge conflict. Thankfully, Git doesn't just leave
you stranded. It marks the problematic area in the file and asks you to
resolve it manually. 
git merge [branch]: Merges the specified branch into the current branch. 
Open the conflicted file and look for the conflict markers (<<<<<<<,
=======, and >>>>>>>). 
1.
Decide if you want to keep only your branch's changes, the other branch's
changes, or a combination of both. 
2.
Once resolved, remove the conflict markers and save the file. 
3.
Run git add [filename] to mark the conflict as resolved. 
4.
Complete the merge with git commit. 
5.
34
Part II: Merging and Handling Conflicts (Day 16)
Shubham Londhe


***

## Page 41

Why is Understanding Merging and Conflict Resolution Essential?: 
Merge conflicts are an inevitable part of collaborative coding. Addressing
them ensures smooth collaboration and a clean codebase. Without
resolving these conflicts, the code remains broken and can't function. By
mastering conflict resolution, you ensure your projects remain on track and
your team can work efficiently. 
❖ Clone or use an existing repository. 
❖ Create a new branch. 
❖ In both the new branch and the main branch, make different changes to the same
line of a file. 
❖ Attempt to merge the new branch into the main branch and observe the conflict. 
❖ Resolve the conflict. 
1. Simulate a Merge Conflict: 
Practical Exercise
❖ Team up with a friend or a colleague. 
❖ Both of you should fork the same repository. 
❖ Make different changes to the same part of a file in your respective forks. 
❖ One of you creates a pull request to the other's repository. Try to merge and
resolve the conflict that arises. 
2. Collaborative Merge Challenge: 
Implement a feature in a branch and then
intentionally create a few conflicts with the main
branch. Merge the feature branch into the main
branch and practice resolving each conflict. 
ADVANCED CHALLENGE:  
Resolving a merge conflict using the command line:
GitHub Guide 
RESOURCES
35
Part II: Merging and Handling Conflicts (Day 16)
Shubham Londhe


***

## Page 42

DAY 17
❖ Advanced Rebasing.
❖ Git Log.
❖ Stash.
❖ Reset. 
❖ Cherry-Picking.
❖ Other Useful Concepts 
Advanced Rebasing, Git Log, Stash, Reset, and More 
Advanced Rebasing:
Git Log: 
Stash: 
Basic Commands: 
Commands: 
Commands: 
Rebasing is the process of moving or combining a sequence of commits to
a new base commit. It's a way to integrate changes from one branch into
another, without creating a merge commit. 
Git log shows a list of commits in a repository. It's a way to see the history
of your repo, allowing you to understand the changes and navigate
through them. 
Stashing takes the changes of the working directory and saves them for
later, allowing you to switch branches without committing your changes. 
git rebase [branch]: Apply any change from the current branch onto
[branch]. 
git log: Show commit logs.
git log --oneline: Show commit logs in a concise format. 
git stash save "message": Save changes with a descriptive message. 
git stash list: List stashed changes.
git stash applies: Apply the latest stashed changes. 
36
Part II: Advanced Rebasing, Git Log, Stash, Reset, and More (Day 17)
Shubham Londhe


***

## Page 43

Reset: 
Cherry-Picking: 
Basic Commands: 
Commands: 
Git reset is used to undo changes in your working directory that haven't
been committed yet. 
Cherry-picking in Git means to choose a commit from one branch and
apply it onto another. 
git reset [commit]: Move the current branch tip to [commit].
git reset --hard [commit]: Move the current branch tip to [commit] and
match the working directory. 
git cherry-pick [commit]: Apply changes introduced by the named
commit. 
.gitconfig: It's a configuration file where you can
set Git parameters for user info, aliases, and more.
.git folder: A hidden folder in your repository
where Git tracks the changes and history. 
OTHER USEFUL CONCEPTS: 
37
Part II: Advanced Rebasing, Git Log, Stash, Reset, and More (Day 17)
Shubham Londhe


***

## Page 44

❖ Create a new feature branch and make a few commits. 
❖ Go to the main branch and make a few commits.
❖ Now, rebase the feature branch onto the main branch. 
❖ Commit three changes sequentially.
❖ Use git reset to go back to the first commit, simulating the need to undo the last
two changes. 
1. Rebase Playground: 
3. Reset Game:  
Practical Exercise
❖ Commit three changes sequentially.
❖ Use git reset to go back to the first commit, simulating the need to undo the last
two changes. 
2. Stashing Challenge: 
❖ Commit a change in one branch.
❖ Use git cherry-pick to apply that change to another branch. 
4. Cherry-Picking Exercise:  
What is the difference between git merge and git
rebase? How would you undo the last commit?
1.
 Describe a scenario where you might use git
stash.
2.
 What is the difference between git reset and git
revert? 
3.
INTERVIEW QUESTIONS AND PRACTICE: 
38
Part II: Advanced Rebasing, Git Log, Stash, Reset, and More (Day 17)
Shubham Londhe


***

## Page 45

DAY 18
❖ Objective.
❖ Tasks: Reflect on Your Git Journey.
❖ Tasks: Design Your Git Cheat Sheet.
❖ Tasks: Learning in Public: Share on LinkedIn. 
❖ Tasks: Engage with the Community.
❖ Why This Exercise? 
Engage, Reflect & Share: Best Practices and Collaboration
in Git 
Objective: 
By the end of this session, learners will have a better understanding of
their own unique journey with Git and will have shared their insights, tools,
and best practices with a wider audience, fostering community learning
and collaboration. 
❖ Think about how you started with Git, the
challenges you faced, and how you overcame them.
❖ List down the best practices you've adopted that
you think set you apart. 
TASK 1: REFLECT ON YOUR GIT JOURNEY
❖ Collate the most valuable commands, tricks, and
insights you've gained throughout the Git sessions.
It can be handwritten notes from your learning, a
digital compilation, or a fancy infographic. Use
tools like Canva, Piktochart, or even simple word
processors. 
TASK 2: DESIGN YOUR GIT CHEAT SHEET: 
39
Part II: Engage, Reflect & Share: Best Practices and... (Day 18)
Shubham Londhe


***

## Page 46

❖ Post your Git cheat sheet on LinkedIn.
❖ Caption it with insights from your reflection:
What unique best practices did you adopt? How has
your Git journey been? What did you learn about
collaboration and version control that you didn't
know before?
❖ Use hashtags like #GitJourney, #LearningInPublic,
#GitBestPractices to increase visibility.
❖ Tag any influencers, educators, or mentors who
inspired you during this learning journey. 
TASK 3: LEARNING IN PUBLIC: SHARE ON LINKEDIN
❖ Spend some time browsing the aforementioned
hashtags. 
❖ Engage with posts from other learners - like,
share, and comment. Collaboration is key!
❖ Offer help, answer questions, or simply
appreciate the efforts of fellow learners. Build
your network and learn from others' experiences. 
TASK 4: ENGAGE WITH THE COMMUNITY 
Reinforces your understanding. 
Builds your personal brand in the tech community. 
Promotes the culture of 'learning in public,' which
can be a powerful tool for growth and networking. 
Why This Exercise?
40
Part II: Engage, Reflect & Share: Best Practices and... (Day 18)
Shubham Londhe


***

## Page 47

41
PART 3 
The Unsung Hero of
the Digital World -
Networking 
What's Next?
We'll dive deep (quite literally, to the ocean floors) and fly high (through
the satellite-studded skies) to explore how data packets navigate this
vast expanse. 
Ever paused to marvel at the marvels of the Internet? Have you
ever typed something into your browser and wondered, "What
exactly happens behind the scenes for this page to load in a
fraction of a second?" 


***

## Page 48

SELF LEARNING
CONNECT THESE DOTS
Let's connect those dots and light up the digital
universe together! 
❖ What is Networking? 
❖ Understanding Data Packets
❖ Routers, Switches, and Hubs
❖ Ethernet vs. Wi-Fi
❖ Network Topologies 
❖ Role of DHCP in IP Assignment.
❖ DHCP Lease Process.
❖ IP Addressing and Subnetting 
❖ Ports and Protocols 
❖ OSI and TCP/IP Models 
❖ How DNS Works? 
❖ Importance of DNS in Web Traffic. 
Introduction to
Networking 
1.
3.Network DeviceS and
Infrastructure 
5.Dynamic Host
Configuration Protocol
(DHCP) 
2.Foundational Concepts 
4.Domain Name System (DNS) 
Instead of me delivering a monologue about networking, let’s make this
interactive. Because, hey, we all learn better when we're actively
involved, right? This approach will not only fuel your curiosity but also
ensure that you build a solid foundation. 
Networking Roadmap for DevOps and Cloud Professionals
DAY 19
42
Part III: Networking Roadmap for DevOps and Cloud Professionals (Day 19)
Shubham Londhe


***

## Page 49

SELF LEARNING
CONNECT THESE DOTS
❖ Transmission Control Protocol
(TCP) vs. User Datagram Protocol
(UDP).
❖ Understanding ICMP (Ping).
❖ Understanding Firewalls Network.
❖ Security Best Practices.
❖ Understanding VPNs and Their Uses.
❖ VPN Tunnels and Protocols.
❖ Understanding SSL/TLS Handshake.
❖ Importance of Encryption in Web
Traffic.
❖ Purpose of NAT in Private and Public
Networks.
❖ Why and How VLANs are Used.
❖ VLAN Tagging and Trunking.
❖ Basics of Load Balancing. 
❖ Importance in Traffic Management.
6.Network Protocols 
8.Firewalls and Network
Security 
10.Virtual Private
Networks (VPN).
12.Secure Socket Layer
(SSL)/Transport Layer
Security (TLS)
7.Network Address
Translation (NAT) 
9.Virtual LAN (VLAN)
11.Load Balancing
43
Part III: Networking Roadmap for DevOps and Cloud Professionals (Day 19)
Shubham Londhe


***

## Page 50

SELF LEARNING
CONNECT THESE DOTS
❖ Basics of Network Monitoring.
❖ Common Tools and Techniques. 
❖ Introduction to SDN
❖ Benefits and Use Cases. 
❖ Understanding IPv4 vs. IPv6
❖ IP Address Allocation and
Management
❖ Understanding CDNs and Their Role
in Web Traffic. 
❖ Benefits of Using CDNs.
❖ Understanding QoS.
❖ Implementing QoS for Traffic
Management. 
❖ The Need for Automation in Networking.
❖ Basics of Infrastructure as Code (IaC).
❖ Intrusion Detection and Prevention     
❖ Systems (IDS/IPS) Securing Network
Devices and Traffic.
13. Network Monitoring
and Troubleshooting 
15.Software-Defined
Networking (SDN)
17.Internet Protocols
19.Content Delivery
Networks (CDN) 
14.Quality of Service
(QoS)
16.Network Automation
18.Network Security and
Best Practices
44
Part III: Networking Roadmap for DevOps and Cloud Professionals (Day 19)
Shubham Londhe


***

## Page 51

Now, here's your challenge: 
For each set of questions, take the initiative to research, explore, and
document your findings. Create a reference guide for yourself. This way,
you aren't just passively consuming content; you're actively building your
resource, tailored to your understanding. 
GitHub Repository: What Happens When... An
insightful deep dive into what happens when
specific networking actions are taken. 
GitHub CodeBits: Top 100 Networking Interview
Questions & Answers.
YouTube Video: TWS Computer Networking Masterclass. 
RESOURCES
45
Part III: Networking Roadmap for DevOps and Cloud Professionals (Day 19)
Shubham Londhe


***

## Page 52

46
PART 4 
Building Logic with
Python: Why It
Matters for DevOps 
What's Next?
Learning Python will arm you with a tool that can:-
Simplify Complex Tasks:
Enhance Problem Solving: 
Bridge Communication Gaps: 
Future-proof Your Career: 
As we stand on the brink of this Python journey, it's essential to
understand why mastering Python, especially building logic
with it, is invaluable for a DevOps professional. 


***

## Page 53

DAY 20
❖ Introduction.
❖ Simplify Complex Tasks: 
❖ Enhance Problem Solving: 
❖ Bridge Communication Gaps: 
❖ Future-proof Your Career: 
Building Logic with Python:Why It Matters for DevOps 
Introduction:
Firstly, what is logic in the context of programming? It's the ability to think
systematically, anticipate outcomes, and design sequences that produce
desired results. When you write a program, you're creating a series of
steps, a logical flow, for the computer to follow. 
Now, transpose that concept to the vast world of DevOps. Here, every day
is about creating, managing, and optimizing workflows—be it deploying
applications, automating infrastructure, or ensuring CI/CD pipelines run
flawlessly. At its heart, DevOps is about efficient and effective workflows,
and what is a workflow if not a logical sequence? 
Simplify Complex Tasks: 
Enhance Problem Solving: 
Bridge Communication Gaps: 
Automation is at the heart of DevOps, and Python is a powerful ally. By
building robust logic with Python, you can automate intricate tasks, saving
time and eliminating human errors.
Python sharpens your problem-solving skills. As you grapple with
programming challenges, you cultivate a mindset that seeks solutions, a
skill vital in the ever-evolving landscape of DevOps. 
With a coding language under your belt, you can communicate more
effectively with developers, making collaborations smoother and more
productive.
47
Part IV: Building Logic with Python:Why It Matters for DevOps (Day 20)
Shubham Londhe


***

## Page 54

Future-proof Your Career: 
The tech world is rapidly integrating development and operations. As tools
and platforms evolve, the line between a developer and a system admin
blurs. Python stands as a bridge between these domains, making you
versatile and more adaptable to change. 
The best learning happens when you're curious. So
always question, experiment, and dive deep into the
logic of things. It's time to make your mark in the
DevOps world!
NOTE
48
Part IV: Building Logic with Python:Why It Matters for DevOps (Day 20)
Shubham Londhe


***

## Page 55

DAY 21
❖ Introduction to Python.
❖ Tasks for the Day.
Introduction to Python and Tasks
Introduction:
Python is an interpreted, high-level, general-purpose programming
language. Due to its simplicity and readability, it's become one of the most
popular languages for a wide range of tasks, including DevOps. 
❖ Depending on your OS, download and install Python. You can find the official
releases at Python's website. 
1. Install Python: 
Practical Exercise - Tasks for the day
❖ After installation, open your terminal or command prompt and type python --
version to check the installed version. 
❖ Study Data Types: Python has several built-in data types like integers, float
(decimal), string (text), list, tuple, etc. 
❖ Spend some time getting familiar with them. The official Python documentation
is a good starting point. 
2. Subtask:
❖ Create a new text file with the extension .py (e.g., hello_devops.py). 
❖ Inside this file, type the following code: print("Hello, DevOps!"). 
❖ Save the file and run it using the terminal or command prompt by navigating to
the directory where you saved it and typing python hello_devops.py. 
❖ Spend some time exploring the Python interactive shell. 
❖ Simply type python in your terminal or command prompt, and you'll enter a mode
where you can type Python commands directly. 
❖ Try doing some basic arithmetic or define simple variables. To exit, you can
type exit(). 
3. First Python Script: 
4. Exploration: 
49
Part IV: Introduction to Python and Tasks (Day 21)
Shubham Londhe


***

## Page 56

With these tasks, you'll have a solid foundational
knowledge of setting up Python and understanding its
basic data types. 
NOTE
❖ Take some time to navigate through Python's official documentation. 
❖ Familiarizing yourself with it now will be invaluable later on. 
❖ The "Beginner's Guide" is a great place to start. 
5. Documentation Dive: 
Practical Exercise - Tasks for the day
50
Part IV: Introduction to Python and Tasks (Day 21)
Shubham Londhe


***

## Page 57

DAY 22
❖ Python Fundamentals.
❖ Tasks for the Day.
Python Fundamentals and Tasks
Introduction:
Python, while known for its simplicity, has powerful features that allow for
complex operations and logic. This chapter will cover basic programming
constructs that are essential for any DevOps engineer. 
❖ In Python, a variable is used to store information that can be referenced and
manipulated. 
❖ There's no need to declare a variable type; Python does this automatically. 
❖ Subtask: Create variables of different types: name = "DevOps", age = 30, salary =
1000.50, and then print each one using the print() function. 
1. Understanding Variables: 
Practical Exercise - Tasks for the day
❖ These are the building blocks of any program. Begin with if, else, and elif. 
❖ Subtask: Write a script that checks if a number is positive, negative, or zero. 
❖ Learn about the two main types of loops in Python: for and while. 
❖ Subtask: Write a script that prints numbers from 1 to 10 using both types of
loops. 
❖ Functions allow for code reuse. Explore the def keyword to create a function. 
❖ Subtask: Create a function named greet that takes a name as a parameter and prints
"Hello, [name]!". 
❖ Python comes with a battery of built-in functions ready to use. 
❖ Subtask: Use the len() function to find the length of your name and the type()
function to check the data type of various variables. 
2. Control Structures: 
3. Loops: 
4. Functions: 
5. Python's Built-in Functions: 
51
Part IV: Python Fundamentals and Tasks (Day 22)
Shubham Londhe


***

## Page 58

❖ These are Python's built-in data structures for storing collections of items. 
❖ Subtask: Create a list of five DevOps tools you've heard of, and try adding,
removing, and accessing items in the list. 
❖ Do the same with a tuple and note the differences. 
6. Lists and Tuples: 
Practical Exercise - Tasks for the day
❖ Python’s help() function is useful for exploring modules, functions, and methods. 
❖ Subtask: In the Python shell, type help(str) to see the methods and attributes
available for string objects. 
❖ Mistakes happen. When you encounter an error, Python will throw an exception. 
❖ Subtask: Deliberately make a syntax error in your code (like missing a closing
parenthesis). 
❖ Note the type of error and the message Python gives you. 
❖ This will help you in troubleshooting in the future. 
7. Python's Interactive Help: 
8. Exploring Errors:
By the end of these tasks, you'll have a strong
foundation in the basic constructs of Python.
Remember, practice is key. The more you code, the
more fluent you'll become. 
NOTE
52
Part IV: Python Fundamentals and Tasks (Day 22)
Shubham Londhe


***

## Page 59

DAY 23
❖ Python's vast standard library and third-party libraries are one of its biggest
strengths.
❖ Subtask: Visit the YouTube resource provided and watch the introductory videos on
Python libraries.
❖ Subtask: Use the pip command to install the requests library: pip install
requests.
❖ Introduction.
❖ Tasks for the Day.
Python Libraries, Cloud Integration, and Data Parsing
Introduction:
Python offers an extensive ecosystem of libraries that can simplify complex
tasks. Coupled with the cloud and data parsing abilities, Python becomes
an indispensable tool for the modern DevOps professional. 
1. Exploring Python Libraries: 
Practical Exercise - Tasks for the day
❖ Many cloud providers offer SDKs (Software Development Kits) in Python, allowing
you to manage and automate cloud resources.
❖ Subtask: Skim through the Hashnode blog you shared to familiarize yourself with
the integration of Python with cloud technologies.
❖ JSON (JavaScript Object Notation) is a lightweight data-interchange format that's
easy to read and write.
❖ Subtask: Write a simple Python script to read a JSON file and print its content.
You can create a mock JSON file for this, like:
❖ Subtask: Extend the script to modify the data and write it back to the JSON file. 
2. Python in the Cloud: 
3. Working with JSON Data: 
53
Part IV: Python Libraries, Cloud Integration, and Data Parsing (Day 23)
Shubham Londhe


***

## Page 60

Practical Exercise - Tasks for the day
❖ Apart from JSON, Python can handle several other data formats, such as XML, CSV,
etc.
❖ Subtask:  Explore Python's csv module and write a script to read a mock CSV file,
then print its content. 
❖ As mentioned in the Hashnode resource, there are several essential libraries for
DevOps and Cloud. 
❖ Subtask: Pick one library from the blog post, such as boto3 (for AWS) or docker,
and install it using pip. Skim through its documentation to understand its basic
functionalities. 
❖ After diving deep into these topics, reflect on your learning journey.
❖ Subtask: List down three key takeaways from today's tasks. It can be something you
found interesting, something challenging, or any new idea you might have
encountered.
4. Other Data Formats: 
5. Exploring More Libraries: 
6. Final Reflection: 
Python Libraries YouTube Series.
Hashnode Blog: Essential Libraries for DevOps and
Cloud. 
RESOURCES
With the completion of these tasks, you will have
ventured into the powerful realm of Python
libraries, integrated cloud services, and data
handling capabilities in Python. This marks the
final day of our guided learning. 
NOTE
54
Part IV: Python Libraries, Cloud Integration, and Data Parsing (Day 23)
Shubham Londhe


***

## Page 61

55
PART 5 
Containerization and
Automation with
Docker and Jenkins 
In the realm of DevOps, learning Docker and automation is
vital. Docker streamlines application deployment, while
automation ensures efficiency and reliability, enabling faster
delivery and improved collaboration in the fast-paced world of
software development and IT operations.


***

## Page 62

DAY 24
❖ Docker: Simplifying Containerization. 
❖ What is a Container? 
❖ Introduction to Docker in Layman's Language.
❖ What is an Image?
Containerization and Automation with Docker and Jenkins 
Docker: Simplifying Containerization
Introduction to Docker in Layman's Language 
What is a Container?
In the world of DevOps, if there's one buzzword that has echoed across
corridors and conference rooms, it's Docker. And today, we demystify it. 
In our house-moving analogy, if containers are the room-sized boxes, then
Docker is the company that provides these boxes, helps you pack, and
ensures the transport goes smoothly. In the tech world, Docker is a
platform that makes creating, deploying, and running these containers
super easy. 
Now, while Docker is arguably the most popular 'company' providing this
container service, it isn't the only one. There are other 'movers' in town. For
instance, Podman is another tool that allows you to manage containers.
Just like Docker, Podman lets you create, deploy, and run applications in
containers.
Imagine you're trying to move your house. Instead of packing each item
individually and hoping they all fit well together in the truck, wouldn't it be
easier to pack an entire room into a giant box and transport that? When
you reach your new home, you just place these room-sized boxes where
they belong. Your house is set, without the hassles of figuring out which
item goes where. 
That's essentially what a container does for software. Instead of
packaging just the software, it wraps up the entire environment—code,
runtime, system tools, system libraries, and settings—into a single 'box'
called a container. This ensures that the software will run consistently,
regardless of where the container is run. 
56
Part V: Containerization and Automation with Docker and Jenkins  (Day 24)
Shubham Londhe


***

## Page 63

What is an Image? 
Let's stretch our analogy a tad more. Before packing up your room into a
container, you take a photo of the room. This photo captures everything—
the arrangement, the items, the color of the walls. If ever in the future, you
want to recreate this exact room, you just look at the photo and set it up. 
In Docker's world, this photo is what we call an 'image'. It's a lightweight,
stand-alone, executable software package that encapsulates everything
needed to run a piece of software, including the code, runtime, system
tools, and libraries. An image becomes the blueprint for containers. Once
you have an image, you can create as many containers from it as you
need. 
Practical Exercise - Tasks for the day
❖ Write a short paragraph or a series of bullet points explaining the concepts of
Docker, Containers, and Images as if you're teaching a friend or colleague. 
❖ This will help solidify your understanding and ensure you've grasped the basics. 
❖ The house-moving analogy was one perspective. 
❖ Can you think of another real-world analogy that describes the relationship
between Docker, Containers, and Images? 
❖ Share your analogy with a peer or on a forum and get feedback. 
❖ Start a blog, if you haven't already. Write a post titled "Docker Demystified: My
First Impressions". Cover the concepts you've learned today, and don't forget to
include: 
● Your personal understanding of each concept. 
● The analogies that helped you grasp them. 
● Any questions or curiosities you still have. 
1. Your Own Words:
2. Real-world Analogy Creation: 
3. Blog Post: 
57
Part V: Containerization and Automation with Docker and Jenkins (Day 24)
Shubham Londhe


***

## Page 64

DAY 25
❖ Docker Installation.
❖ Note on Using Linux (EC2 Instance).
❖ Post-Installation Steps for Linux.
❖ Why Add Your User to the Docker Group? 
❖ Tasks.
Docker Installation and some key points
Docker Installation: 
1. Docker Desktop for Windows:
2. Docker Desktop for Mac:
3. Docker Desktop for Linux:
Docker is a platform-independent tool, which means it can be run on
various operating systems. However, the installation process varies slightly
depending on the OS. Let's walk through the primary installation methods
for the most popular platforms. 
For Windows 10 64-bit (Pro, Enterprise, and Education editions), you can
use Docker Desktop. It integrates nicely with Windows and provides a GUI
for easy management.
 Visit the Docker Hub to download Docker Desktop for Windows.
 After installation, you can access Docker both from the Command
Prompt and Docker Desktop GUI. 
Similar to Windows, Docker offers a friendly desktop version for MacOS.
Visit the Docker Hub to download Docker Desktop for Mac.
 Post installation, you can manage Docker containers directly from the
terminal or via the GUI. 
Technically, Docker doesn't have a "Docker Desktop" version for Linux
because Linux is Docker's native environment. Instead, you install Docker
CE (Community Edition).
58
Part V: Docker Installation and some key points (Day 25)
Shubham Londhe


***

## Page 65

Note on Using Linux (EC2 Instance): 
Post-Installation Steps for Linux: 
Why Add Your User to the Docker Group? 
Using Docker on a native Linux environment, such as an AWS EC2 instance,
is arguably the most efficient way to experience Docker. It avoids the
overhead of virtualization that you might encounter on Windows or Mac. 
After installing Docker on Linux, you might not want to precede every Docker
command with sudo. To avoid this: 
Add your user to the docker group: sudo usermod -aG docker $USER 
This command adds the current user to the Docker group, granting
permission to run Docker commands without sudo. 
By default, Docker runs as the root user, requiring users to prefix every
Docker command with sudo. By adding your user to the docker group, you
grant regular users permission to run Docker commands, enhancing ease
of use. However, be cautious: this also means that any processes
(including those in containers) that break out of Docker will have root
privileges on the host machine. 
Remember to log out and log back in so that your
group membership is re-evaluated or type newgrp
docker for the changes to take effect immediately. 
NOTE
Practical Exercise
❖ Run the following command in your terminal or command prompt: 
 -> docker --version
❖ This command will display the installed version of Docker. Make sure the output
aligns with the version you installed. 
1. Verify Docker Installation: 
59
Part V: Docker Installation and some key points (Day 25)
Shubham Londhe


***

## Page 66

Practical Exercise
❖ Docker provides a simple "Hello World" container, which, when run, sends a
Hello World message to your screen. This is a great way to confirm that Docker can
download and run containers. 
❖ Run the following command: 
 -> docker run hello-world
❖ Upon execution, Docker will attempt to find the "hello-world" image locally. If
it's not present (which it won't be the first time you run this), Docker will
fetch the image from Docker Hub and then run it. You should see a message
indicating that Docker is working correctly.
❖ After running the Hello World container, the image is now saved on your system.
You can view the images stored locally using: 
 -> docker images
❖ This will display a list of images, and you should see the hello-world image
listed. 
❖ The more you interact with Docker commands, the more comfortable and efficient
you'll become. Don't hesitate to explore further, read the Docker documentation,
or try running other containers from the Docker Hub.
2. Test Docker with Hello World: 
3. List Docker Images: 
60
Part V: Docker Installation and some key points (Day 25)
Shubham Londhe


***

## Page 67

DAY 26
❖ Docker Images: The Blueprints of Containers.
❖ Running and Interacting with Containers.
❖ Common Commands and Their Nuances.
Delving into Docker Images and Containers 
1. Docker Images: The Blueprints of Containers
Think of Docker images as the blueprints of your containers. They contain
the instructions to initiate a specific environment. 
Today, we'll get a bit deeper into Docker by understanding images and
containers. By the end of this day, you'll be interacting with a container in
real-time. 
Practical Exercise
❖ Pull a Basic Image: To fetch an image from Docker Hub, use the pull command. 
 -> docker pull ubuntu:latest
This command pulls the latest Ubuntu image. 
❖ List Available Images: Once the pull is completed, check the images present on
your system. 
 -> docker images
This will display all images you've pulled or built. You should see the ubuntu
image you just pulled. 
Tasks:
61
Part V: Delving into Docker Images and Containers (Day 26)
Shubham Londhe


***

## Page 68

01
2. Running and Interacting with Containers: 
Common Commands and Their Nuances: 
Containers are instances of Docker images. When you want to run a
program, you initiate a container from an image. 
-> docker ps: Lists running containers. To see all containers, including
stopped ones, use -> docker ps -a. 
-> docker stop [CONTAINER_ID]: Stops a running container. 
-> docker start [CONTAINER_ID]: Starts a stopped container. 
-> docker rm [CONTAINER_ID]: Removes a container. Ensure it's stopped
before doing this. 
-> docker rmi [IMAGE_ID]: Removes an image. Ensure no containers are
using 
the image. 
Practical Exercise
❖ Run and Interact with an Ubuntu Container: 
 -> docker run -it ubuntu /bin/bash
❖ This command initializes a container from the Ubuntu image and lets you
interact with it using the bash shell. The -it flags allow interactive processes
(like a bash shell) to run continuously. 
❖ Inside the Container: Now, you're inside the container's environment. Try these
commands: 
 -> ls - Lists files and directories.
 -> pwd - Prints the working directory.
 -> echo "Hello from inside the container!" - Outputs the provided string. 
Tasks:
62
Part V: Delving into Docker Images and Containers (Day 26)
Shubham Londhe


***

## Page 69

01
Practical Exercise
❖ Run Multiple Containers: Try pulling and running other images like nginx,
alpine, or httpd. Remember to use docker ps to manage your running containers. 
❖ Interact with Multiple Containers: Run two different containers and switch
between their interactive shells. 
❖ Clean-Up Exercise: Pull a few images, run containers from them, stop those
containers, and then remove both containers and images. This will familiarize you
with the lifecycle of images and containers. 
❖ Environment Variables: Start a container with an environment variable and
print it. Use -e flag. For example: 
 -> docker run -e MY_VARIABLE="Hello Docker" ubuntu echo $MY_VARIABLE
❖ REMEMBER: These exercises will help you understand the practical side of
Docker. The more scenarios you experience, the better equipped you'll be in real-
world applications. 
63
Part V: Delving into Docker Images and Containers (Day 26)
Shubham Londhe


***

## Page 70

DAY 27
❖ Introduction.
❖ Docker Networking Basics.
❖ Networking with standalone containers | Docker Docs.
❖ Tasks.
Into Docker Networking 
Introduction:
 Docker Networking Basics: 
Docker, at its core, is about creating isolated environments for your
applications. But often, these isolated containers need to talk to each
other, to the host machine, or to the external world. Today, we dive into
how Docker handles networking and data storage.vice versa 
Every Docker container is assigned its IP address and can communicate
with other containers using that IP. Docker provides different network
modes, each serving a specific purpose: 
bridge: The default network type. Creates a virtual bridge between
the host and containers. Containers can communicate with each other
and access the internet, but are isolated from the host network. 
1.
host: Containers share the host network stack and see the host's
network interfaces directly. They are not isolated and port bindings are
published directly on the host. 
2.
overlay: Used for distributed container networks across multiple
Docker hosts. Allows containers on different hosts to communicate
directly. 
3.
macvlan: Assigns each container a unique MAC address, allowing
them to appear as physical devices on the host network. 
4.
ipvlan: Provides precise control over IP addresses and VLAN tags for
containers. 
5.
The bridge network is suitable for most use cases
where some network isolation is needed. The host
network is useful when you want to expose container
ports directly on the host. 
NOTE
64
Part V: Into Docker Networking (Day 27)
Shubham Londhe


***

## Page 71

Common Commands and Their Nuances: 
Docker networking works by manipulating iptables rules to route traffic to
containers. Containers have their own network namespaces that provide
isolation. 
When using Docker Compose, services within the same Compose file are
automatically connected to a default network, allowing them to communicate.
You can also define custom networks that only some services are connected
to. 
Networking with standalone containers | Docker Docs 
 What is the default Docker network used for container communication? 
 Besides ip addresses, what other names can be used for container
communication?
 How do you determine a container's IP address on a Docker net U have to
search for the above questions... 
Docker Networking | project 
-> docker network create
-> docker network connect
-> docker network disconnect
-> docker network rm
Inspect Default Network: Use the following
command to inspect the default bridge network. 
   -> docker network inspect bridge
Run Containers in Different Network Modes: Start
containers in bridge, host, and none network
modes and observe the differences. 
TASKS
Common Commands and Their Nuances: 
-> docker network ls: Lists all networks. 
-> docker network create --driver [TYPE] [NAME]: Creates a custom
network of a specified type. 
-> docker network rm [NAME]: Removes a specified network. 
65
Part V: Into Docker Networking (Day 27)
Shubham Londhe


***

## Page 72

Practical Exercise
❖ Run two containers inside the same custom bridge network. 
❖ Install ping or curl utilities and test communication using container names. 
❖ Run two containers on different networks and attempt communication. 
❖ Observe the isolation provided by Docker's network modes. 
❖ Apart from bridge and host, explore other network drivers like overlay and
macvlan. 
❖ Research their use cases.
1. Communication Between Containers: 
2. Isolation: 
3. Exploring Docker Network Drivers: 
By understanding Docker's networking capabilities,
you're equipped to set up complex, interconnected
applications with multiple containers that can
securely and efficiently communicate with each
other. 
NOTE
66
Part V: Into Docker Networking (Day 27)
Shubham Londhe


***

## Page 73

DAY 28
❖ Introduction.
❖ Understanding Docker's Storage Mechanics.
❖ Tasks.
Docker Data Management - Volumes and Bind Mounts 
Introduction:
Understanding Docker's Storage Mechanics: 
For containers to be truly portable, they shouldn’t store data within them.
This is where Docker volumes come in. They provide the ability to store and
manage data outside of the container's lifecycle. 
Handling data and ensuring its persistence across container lifecycles is a
fundamental aspect of containerization. Docker offers various
mechanisms, primarily Volumes and Bind Mounts, to manage data.
Understanding these is essential, especially when deploying applications
that require data persistence like databases. 
By default, the data in a container is ephemeral; it gets deleted when the
container is removed. This is where volumes and bind mounts come into
play, allowing data to persist beyond a container's life. 
Volumes: Managed by Docker, volumes are the preferred mechanism for
persisting data. They are stored outside of the container filesystem,
ensuring data isn't lost when the container is deleted. 
Bind Mounts: This relies on the directory structure of the host machine. A
directory (or file) on the host system is mounted into a container. It's
suitable for specific scenarios, such as developing applications where you
need to reflect changes immediately inside the container. 
67
Part V: Docker Data Management - Volumes and Bind Mounts (Day 28)
Shubham Londhe


***

## Page 74

Practical Exercise
❖ -> docker volume create myvolume
❖ -> docker volume inspect myvolume
❖ -> docker run --name mysqltest -e MYSQL_ROOT_PASSWORD=my-secret-pw -d
  -> mysql:latest
❖ Delete and Recreate the Container: 
Observe that the data is lost. 
Run a MySQL Container with a Volume: 
-> docker run --name mysqlvol -e MYSQL_ROOT_PASSWORD=my-secret-pw -v
-> mysql_data:/var/lib/mysql -d mysql:latest
❖ Again, add some data into the database. 
❖ Delete and Recreate the Container:
❖ Now, the data should persist, showcasing the importance of volumes in stateful
applications. 
❖ -> docker run -d --name=mycontainer -v myvolume:/app nginx
❖ Task: Database Persiste ❖
❖ Add some data into the database ❖
1. Create a Volume: 
2. Inspect the Volume: 
1. Run a MySQL Container without Volumes: 
3. Run a Container with Volume Attached: 
❖ -> docker run -d --name=mybindcontainer -v
   -> /path/on/host:/path/in/container nginx
4. Bind Mount a Host Directory: 
68
Part V: Docker Data Management - Volumes and Bind Mounts (Day 28)
Shubham Londhe


***

## Page 75

Volume Manipulation: Create, inspect, and delete
volumes. Practice attaching them to different
containers and observe data persistence. 
1.
Bind Mount Practice: Make changes to files on
your host system and observe how they reflect
inside a container when using bind mounts. 
2.
Multiple Mount Points: Run a container with both
a volume and a bind mount attached to different
paths. Explore the nuances between them. 
3.
KEY POINTS
Understanding Docker's data management mechanics
ensures you can design systems that preserve
critical data across container restarts, deletions,
and migrations. 
NOTE
69
Part V: Docker Data Management - Volumes and Bind Mounts (Day 28)
Shubham Londhe


***

## Page 76

DAY 29
❖ Introduction.
❖ Understanding Docker Compose.
❖ Tasks.
❖ Real-World Task: WordPress Deployment.
Docker Compose - Orchestrating Multi-Container
Applications 
Introduction:
Understanding Docker Compose: 
In many real-world scenarios, applications aren't just a single container
but rather a set of interlinked containers that work together. For instance,
a web application might consist of a web server, a database, and a
cache. Managing such multi-container setups individually can be
cumbersome. Docker Compose offers a solution by allowing you to define
and run multi-container Docker applications. 
Docker Compose: A tool for defining and running multi-container Docker
applications. With Compose, you use a docker-compose.yml file to
configure your app's services, networks, and volumes. 
Practical Exercise
❖ Depending on your OS, follow Docker's official documentation to install Docker
Compose. 
❖ Create a docker-compose.yml file for a simple Python Flask application with a
Redis database. 
1. Install Docker Compose:
2. Simple Docker Compose File:
70
Part V: Docker Compose - Orchestrating... (Day 29)
Shubham Londhe


***

## Page 77

Practical Exercise
❖ -> docker-compose up
❖ ->  docker-compose down
❖ Deploy a WordPress site using Docker Compose, showcasing a real-world use case
of multi-container orchestration. Your docker-compose.yml might look something
like this: 
❖ Real-World Task: WordPress Deployment ❖
3. Run the Compose File: 
4. Stop the Compose Services: 
71
Part V: Docker Compose - Orchestrating... (Day 29)
Shubham Londhe


***

## Page 78

Practical Exercise
❖ Docker Compose Commands: Familiarize yourself with commands such as docker-
compose start, docker-compose stop, docker-compose ps, and docker-compose logs. 
❖ Multi-Service Networking: Explore how services in the same Docker Compose
setup communicate with each other using service names as hostnames. 
❖ Environment Variables with Docker Compose: Use environment variables in your
docker-compose.yml file to make your setup more configurable. 
Docker Compose streamlines the management and
orchestration of multi-container applications,
making complex deployments as simple as writing a
configuration file and running a command. As
applications grow in complexity, Docker Compose
becomes an invaluable tool in a developer's toolkit. 
NOTE
72
Part V: Docker Compose - Orchestrating... (Day 29)
Shubham Londhe


***

## Page 79

DAY 30
❖ Introduction to Dockerfile.
❖ Tasks.
❖ Real-World Task: Customized Database Image.
Building Custom Docker Images - Dockerfile Basics 
Introduction:
Topics Covered: 
Dockerfile: It's a textual script that contains all the commands a user
would call to assemble an image. Using the docker build command,
Docker reads these instructions and constructs a final image. 
Understanding Base Images: Starting point for building your image. 
Dockerfile Directives: FROM, RUN, CMD, ADD, COPY, EXPOSE,
WORKDIR, ENV, and others. 
Layering in Docker Images: Every instruction in a Dockerfile creates
a new layer in the image. 
Tasks:
❖ 1. Your First Dockerfile: Create a basic Dockerfile to set up a simple Python
Flask web application. Here's a basic example: 
73
Part V: Building Custom Docker Images - Dockerfile Basics (Day 30)
Shubham Londhe


***

## Page 80

Tasks:
❖ ->   docker build -t flask-app:latest .
❖ ->   docker run -p 4000:80 flask-app:latest
❖ Suppose your application requires specific data pre-loaded into a database.
Instead of manually entering data each time a container starts, you can customize
a MySQL image to have data pre-loaded. 
❖ You'll need SQL scripts to set up the database schema and load data. Create a
Dockerfile that starts from the official MySQL image, adds your scripts, and
configures the container to run them on startup. 
2. Building the Image: Use the following command to build your
Docker image: 
3. Running Your Custom Image: After building, run your custom
Flask app image: 
❖ Real-World Task: WordPress Deployment ❖
Hands-On Exercises:
❖ Optimizing Image Size: Explore using different base images, such as Alpine
variants, to reduce the size of your final image. Compare the sizes using docker
images. 
❖ Using .dockerignore: Like .gitignore, .dockerignore helps you exclude files
that aren't needed in the image, resulting in faster builds and smaller images. 
❖ Multi-stage Builds: Create Dockerfiles that use multi-stage builds. This
advanced technique helps in creating optimized images especially useful for
compiled languages. 
❖ Tagging and Pushing Images: Tag your custom images and push them to Docker Hub
or another registry. Understand the importance of tagging in versioning and
distribution. 
74
Part V: Building Custom Docker Images - Dockerfile Basics (Day 30)
Shubham Londhe


***

## Page 81

DAY 31
❖ Tasks.
❖ Bonus Task.
Consolidation and Creation of a Docker Cheat Sheet 
Tasks:
❖ By revisiting all the Docker commands and concepts, you're reinforcing your
memory and understanding. 
1. Reinforcement: 
❖ For today's exercise, your mission is to create a comprehensive Docker cheat
sheet. This is a summary of all the important Docker commands and concepts you've
learned over the past days. This task serves multiple purposes: 
❖ Once you've made your cheat sheet, you can refer back to it anytime you need
to quickly remember a Docker command or concept. 
2. Quick Reference: 
❖ By sharing your cheat sheet online, you can help others in their Docker
journey and get feedback which might help you refine your understanding further. 
3. Sharing & Feedback: 
Also dont forgot to mention Best Practices, for
example while creating multi stage dockerfile. 
NOTE
Bonus Tasks:
❖ If you're up for a challenge, try to make your cheat sheet interactive. For
instance, you could create a web page where clicking on a Docker command displays
its description and example. 
75
Part V: Consolidation and Creation of a Docker Cheat Sheet (Day 31)
Shubham Londhe


***

## Page 82

76
PART 6
CI/CD - The Heartbeat
of DevOps 
Continuous Integration (CI) and Continuous
Deployment/Delivery (CD) are software development practices
that emphasize frequent commits to the main branch and
automated testing and deployments. 


***

## Page 83

DAY 32
❖ Understanding CI/CD - The Foundation of Modern DevOps.
❖ Key Concepts in CI/CD.
❖ Benefits of CI/CD: 
❖ CI/CD in the Real World:
❖ Stepping into Jenkins - The Automation Maestro 
❖ Setting Up and Getting Started with Jenkins: 
❖ Your First Dive into Jenkins: 
❖ Jenkins in the CI/CD World: 
CI/CD - The Heartbeat of DevOps 
Understanding CI/CD - The Foundation of Modern DevOps 
Continuous Integration (CI) and Continuous Deployment/Delivery (CD) are
software development practices that emphasize frequent commits to the
main branch and automated testing and deployments. 
Key Concepts in CI/CD: 
Continuous Integration: Involves automatically testing each change
done to your codebase, ensuring early detection of integration bugs.
Continuous Delivery: Ensures your codebase is always in a deployable
state, making releases painless and quick. 
Continuous Deployment: A step further than Continuous Delivery - every
change that passes all stages of the production pipeline is released
automatically. No human intervention! 
77
Part VI: CI/CD - The Heartbeat of DevOps (Day 32)
Shubham Londhe


***

## Page 84

CI/CD in the Real World:
    Consider an example where a team is building a web application: 
Developers commit changes to the repository. 
A CI server automatically picks up the changes, runs unit and
integration tests. 
If tests pass, the CD process deploys the application to a staging
server. 
Further tests (UAT, load tests) are run. 
If everything looks good, the application is deployed to production. 
Monitoring tools observe the application in production to ensure
everything runs smoothly. 
Tasks/Exercises: 
Identify Stages in Your Workflow: Reflect on a past project or an ongoing one.
Can you identify stages that can be integrated into a CI/CD pipeline? 
1.
Tool Research: There are many tools in the CI/CD ecosystem. Make a list of
tools you've heard of or used (like Jenkins, Travis CI, CircleCI) and write a
brief note on each. 
2.
❖ What's Jenkins?
Jenkins, an open-source automation server, fits perfectly into the CI/CD
ecosystem, enabling automated builds, tests, and deployments. 
❖ Installation: Jenkins is versatile, offering both a standalone application and
integration into Java application servers. 
❖ Configuration: On the first launch, Jenkins offers a setup wizard guiding
users through plugin selection and admin user creation. 
1. Stepping into Jenkins - The Automation Maestro 
2. Setting Up and Getting Started with Jenkins: 
78
Part VI: CI/CD - The Heartbeat of DevOps (Day 32)
Shubham Londhe


***

## Page 85

Your First Dive into Jenkins: 
Your First Jenkins Job: Create a 'Freestyle project', add basic build
steps, and watch Jenkins work its magic. 
1.
Integration with SCM: As you evolve, Jenkins seamlessly integrates with
Source Code Management tools (like Git), pulling the latest code for
build and deployment. 
2.
Jenkins in the CI/CD World: 
Pipelines: Jenkins supports the creation of pipelines, providing an
integrated suite of plugins to support building, deploying, and
automating any project.
 
Distributed Builds: Jenkins' master-slave architecture allows the
distribution of builds, running builds on different machines, and
environments. 
Tasks and Exercises: 
❖ Dive into Jenkins: Install Jenkins and set up a simple job. Get familiar with
the interface. 
The CI/CD Process in a Cloud-Native World
What is cloud native continuous integration?
|GitLab
Tutorials overview official docs.
RESOURCES & READINGS 
79
Part VI: CI/CD - The Heartbeat of DevOps (Day 32)
Shubham Londhe


***

## Page 86

DAY 33
❖ Understanding Jenkins Jobs.
❖ Managing and Monitoring Jobs.
❖ Tasks/Exercises.
Building and Managing Jobs in Jenkins 
Understanding Jenkins Jobs 
A job in Jenkins represents a runnable task which is controlled and
monitored by Jenkins. It's the cornerstone of Jenkins' functionality, enabling
automation in CI/CD pipelines. 
Types of Jobs in Jenkins: 
Managing and Monitoring Jobs:
Freestyle projects: The simplest type of job; great for basic build and
deploy tasks. 
Pipeline projects: More advanced, allowing complex workflows by
defining stages and steps. 
Matrix projects: Useful to test on multiple platforms or configurations
simultaneously. 
Maven projects: Specifically tailored for Maven (Java) projects. 
External projects: Jobs that manage tasks running outside of Jenkins. 
Build History: Every time a job runs, Jenkins keeps a record. You can
check the build history to see past runs, their status, and logs. 
Workspace: Each Jenkins job has a workspace directory where Jenkins
runs the build. It’s a directory on the Jenkins master/node machine. 
Console Output: For every build, Jenkins provides console output logs,
which detail everything that happened during the build. Crucial for
troubleshooting. 
80
Part VI: Building and Managing Jobs in Jenkins (Day 33)
Shubham Londhe


***

## Page 87

Tasks/Exercises: 
❖ Set up a Freestyle job for a basic build.
❖ Create a Matrix job to simulate a multi-configuration test. 
❖ Define a simple  Pipeline job with at least two stages. 
❖ Trigger a few builds and examine the console output. Can you understand the
flow of events? 
❖ Set up a Freestyle project in Jenkins.
❖ In the build step, select 'Execute shell' or 'Execute Windows batch command'
based on your system.
❖ Enter the command to echo "Hello World!".
❖ Save and run the job. The console output should display "Hello World!". 
1. Create Different Job Types: 
3. Analyze Console Output: 
2. Create a Freestyle Pipeline to Print "Hello World!": 
EASIEST Jenkins CICD Pipeline Tutorial for DevOps
Engineers // DevOps ...
RESOURCES 
81
Part VI: Building and Managing Jobs in Jenkins (Day 33)
Shubham Londhe


***

## Page 88

DAY 34
❖ Introduction to Jenkins Plugins.
❖ Essential Jenkins Plugins.
❖ Integrating Jenkins with Version Control Systems (VCS).
Jenkins Integrations and Plugins 
Introduction to Jenkins Plugins 
Integrating Jenkins with Version Control Systems (VCS): 
Plugins are essential for Jenkins. They represent the tools that allow Jenkins
to integrate with various software tools, transforming it from a simple
automation server to a powerful CI/CD tool. 
Most software projects today use VCS like Git. Jenkins plugins for VCS
allow seamless integration.
1. What are Jenkins Plugins?
2. Installing and Managing Plugins: 
Essential Jenkins Plugins: 
They are essentially tools designed to increase Jenkins' functionality,
allowing it to integrate with almost every part of the CI/CD toolchain. 
Go to the Jenkins dashboard, select 'Manage Jenkins', then 'Manage
Plugins'. 
There are four tabs: Updates, Available, Installed, and Advanced. 
You can browse available plugins, check for updates to currently installed
ones, and see which plugins you've already added. 
Source Code Management (SCM) Plugins: e.g., Git, GitHub, Bitbucket. 
Build Tools Plugins: e.g., Maven, Gradle. 
Containerization & Deployment Plugins: e.g., Docker, Kubernetes. 
Notification Plugins: e.g., Email Extension, Slack Notification. 
UI/UX Plugins: e.g., Blue Ocean, Simple Theme Plugin. 
82
Part VI: Jenkins Integrations and Plugins (Day 34)
Shubham Londhe


***

## Page 89

Tasks/Exercises: 
❖ Navigate to the 'Available' tab under 'Manage Plugins'. Browse and familiarize
yourself with some of the popular plugins available.
❖ Install a notification plugin (like Slack Notification). Integrate it with a
Slack workspace and set Jenkins to send a message upon successful builds. 
❖ If you haven't done this yet, integrate Jenkins with a Git repository and
ensure that Jenkins can pull the latest code. 
1. Plugin Exploration:
3. Notification Setup:
2. Integrate Jenkins with Git:
Online Resource: Jenkins' official guide on
managing plugins.
RESOURCES 
Jenkins' strength is its adaptability, which is
largely due to its vast plugin ecosystem. Whether
it's source code management, building, testing,
deploying, or even notifications, there's likely a
plugin for every tool you need. 
NOTE
83
Part VI: Jenkins Integrations and Plugins (Day 34)
Shubham Londhe


***

## Page 90

DAY 35
❖ Why Integrate Jenkins with Docker? 
❖ Setting up Jenkins inside a Docker Container.
❖ Integrating Jenkins with Version Control Systems (VCS).
❖ Running Jenkins in Docker.
❖ Granting Docker Access.
Integrating Jenkins with Docker 
Why Integrate Jenkins with Docker? 
Jenkins and Docker are two powerful tools, and when integrated, they can
automate the entire lifecycle of applications in a CI/CD pipeline. By
combining Jenkins, a continuous integration tool, with Docker, a
containerization tool, you can streamline builds, tests, and deployments in
isolated environments. 
Setting up Jenkins inside a Docker Container: 
Granting Docker Access: 
1. You can run Jenkins itself inside a Docker container. This ensures that
Jenkins always runs in the same environment. 
But better way try to install it manually! 
Jenkins inside a Docker container will need access to the Docker daemon
to run commands. By mounting the Docker socket, you allow the Jenkins
container to communicate with the Docker daemon. 
Running Jenkins in Docker:
84
Part VI: Integrating Jenkins with Docker (Day 35)
Shubham Londhe


***

## Page 91

Tasks/Exercises: 
❖ Create a Jenkins project that clones a repository containing a Dockerfile and
a docker-compose.yml. 
❖ Add a build step that runs docker-compose up -d to start multiple containers
defined in the compose file. 
❖ As a post-build step or a cleanup step, run docker-compose down to stop and
remove the containers. 
❖ Create a Jenkins job that builds a Docker image from a Dockerfile in the SCM
repository and then pushes it to DockerHub or another container registry. Make
sure to use appropriate credentials for pushing. 
1. Dockerized Jenkins Job:
2. Docker Build and Push: 
❖ Create a Jenkins job that accepts parameters like IMAGE_NAME and TAG. Use
these parameters in Docker commands within the job to allow dynamic operations. 
❖ Schedule a Jenkins job that runs periodically (e.g., once a week) to remove
old Docker images from the system, freeing up space. 
3. Parameterized Docker Commands: 
4. Cleanup Old Docker Images:
Live DevOps Project for Resume - Jenkins CICD with
GitHub Integration
RESOURCES 
Integrating Jenkins and Docker unlocks powerful
CI/CD capabilities. Containerizing builds ensures
consistency, and automating Docker operations with
Jenkins ensures efficiency.
NOTE
85
Part VI: Integrating Jenkins with Docker (Day 35)
Shubham Londhe


***

## Page 92

DAY 36
❖ Introduction to Jenkins Pipelines.
❖ Declarative vs. Scripted Pipelines.
❖ Advantages of Declarative Pipelines.
❖ Creating Your First Declarative Pipeline.
❖ Tasks/Exercises.
Jenkins Declarative Pipelines: Deep Dive 
Introduction to Jenkins Pipelines:
Declarative vs. Scripted Pipelines:
Jenkins Pipelines provide an extensible set of tools for modeling simple-to-
complex delivery pipelines as code. The "as code" nature of Pipelines
means the pipeline, its stages, and the actions to take at each step are
saved as a script. This script can then be managed in source control,
promoting collaboration and reusability. 
At the core, both Declarative and Scripted Pipelines are fundamentally
based on the Groovy DSL, but there are key differences in their design and
syntax. 
1. Declarative Pipelines: 
Structured and Simplified: Use a more rigid structure and offer a simpler,
more straightforward syntax.
 Jenkinsfile: Typically begins with a pipeline block.
 Syntax: Each section of the pipeline is predefined. You can't write
arbitrary Groovy code. 
2. Scripted Pipelines: 
Flexible and Complex: They are based on a subset of the Groovy scripting
language. Hence, you can use most Groovy language features.
 Jenkinsfile: Starts with a node block.
 Syntax: More flexibility, but with greater complexity. 
86
Part VI: Jenkins Declarative Pipelines: Deep Dive (Day 36)
Shubham Londhe


***

## Page 93

RESOURCES 
Advantages of Declarative Pipelines: 
Readable Structure: Easier to read, making it better suited for beginners. 
Built-in Error Checking: Contains a linter tool that can be used to verify the
syntax.
Stage-based View: Better visualization in the Jenkins UI, with stages clearly
defined. 
Jenkins Declarative CI/CD Pipeline for DevOps
Engineers // Live Project ...
Creating Your First Declarative Pipeline:
The essence of a Declarative Pipeline is the clear definition of stages and
steps. 
87
Part VI: Jenkins Declarative Pipelines: Deep Dive (Day 36)
Shubham Londhe


***

## Page 94

Tasks/Exercises: 
❖ Using the above example, set up a new Jenkins job. Define it as a Pipeline job
and use the provided script as the Pipeline script.
❖ After running the job, view the Blue Ocean visualization. Notice how each
stage is visually represented.
1. Create a Basic Declarative Pipeline: 
2. Pipeline Visualization: 
❖ Modify the Pipeline script to introduce errors intentionally, like a missing
steps block. Use the built-in linter to validate the script and notice the
feedback. 
3. Introduce Errors:
Declarative vs. Scripted: Pipeline
The Apache Groovy programming language -
Documentation
RESOURCES 
88
Part VI: Jenkins Declarative Pipelines: Deep Dive (Day 36)
Shubham Londhe


***

## Page 95

DAY 37
❖ Jenkins Master (Server).
❖ Jenkins Agent.
❖ Why Master-Agent Architecture?
❖ Pre-requisites for Setting up an Agent.
Scaling Jenkins: Master-Agent Architecture
Jenkins Master (Server):
Jenkins Agent:
Why Master-Agent Architecture?
The heart of the Jenkins setup. The master manages, schedules, and
monitors the build system. It's the orchestrator, directing operations: 
Agents are the executors. They do the heavy lifting: 
A single Jenkins master can manage a small team or project. But as
teams, projects, or build complexities grow, distributing the load becomes
vital. Agents assist in: 
Primary Role: Orchestrating the entire CI/CD workflow, from source
code management to deployment. 
Key Configurations: All vital settings and configurations reside here. 
User Interface: Users interact with Jenkins through the web UI served
by the master. 
Execution Role: Performs the actual steps defined in the job. From
cloning repositories, building the code, to tests and deployments. 
Labelled Identity: Each agent has a unique label to distinguish it,
helping direct specific tasks or builds to particular agents. 
Distribution: By adding more agents, Jenkins can distribute the
workload, running multiple jobs in parallel across different
environments. 
Scalability: Handle more builds and jobs simultaneously. 
Versatility: Different agents can have different environments, tools, or
configurations. 
Efficiency: Reduce the load on the master, ensuring it remains
responsive. 
89
Part VI: Scaling Jenkins: Master-Agent Architecture (Day 37)
Shubham Londhe


***

## Page 96

Pre-requisites for Setting up an Agent 
Fresh Ubuntu 22.04 (or any other OS) installation. 
Ensure Java is installed, matching the version on the Jenkins master. 
Docker is installed if containerized builds are required. 
Ensure correct rights, permissions, and ownership for Jenkins users. 
Tasks/Exercises: 
❖ Create a new AWS EC2 instance. 
❖ Install the necessary software (Java, Docker). 
❖ From Jenkins master, navigate to "Manage Jenkins" -> "Manage Nodes and Clouds"
-> "New Node". 
❖ Name your node, select 'Permanent Agent', and specify the number of executors. 
❖ Enter the SSH key details and ensure the master can communicate with the
agent. 
❖ Verify the agent's status under the "Nodes" section. 
❖ Guide: Reference the provided article for a step-by-step walkthrough. 
❖ Go back to your Jenkins jobs created on Day 26 and Day 27. 
❖ Update the job configurations, specifying the new agent's label in the
"Restrict where this project can be run" section. 
❖ Trigger the jobs and monitor their execution on the new agent.
❖ Create a new Jenkins job. 
❖ Design the job to print the environment variables (env command) and 
installed software versions (like java -version and docker --version). 
❖ Execute the job on the agent to verify its setup. 
❖ Design a Jenkins job that has parallel stages. 
❖ Configure each stage to run on a different agent (including master). This 
will help you understand load distribution and parallel execution. 
1. Setting Up a Jenkins Agent: 
2. Run Jobs on the New Agent: 
3. Agent Environment Validation: 
4. Parallel Execution: 
90
Part VI: Scaling Jenkins: Master-Agent Architecture (Day 37)
Shubham Londhe


***

## Page 97

91
PART 7
Introduction to
Kubernetes
While Kubernetes might seem like just another tool in a DevOps
engineer's arsenal, it's so much more than that. It's a culture
shift, a movement towards more efficient and scalable
systems. Whether you're a seasoned DevOps professional or a
budding engineer, the coming chapters promise a deep dive
into the world of Kubernetes. 


***

## Page 98

DAY 38
❖ Introduction to Kubernetes. 
❖ Why Kubernetes? 
❖ Key Concepts in Kubernetes.
❖ Setting Up Your Kubernetes Environment.
Introduction to Kubernetes and Overview
Introduction to Kubernetes. 
In the early days of computer science, systems were isolated entities,
running singular programs. As the digital era flourished, the need for
interconnected systems became paramount, and thus, began the age of
distributed systems. 
At its core, Kubernetes, often shortened to K8s, is an open-source
platform designed to automate the deployment, scaling, and operation of
application containers. But why containers, one might ask? In the ever-
evolving world of software development, containers provided a consistent
environment for applications, ensuring that the phrase "it works on my
machine" became nearly obsolete. Containers encapsulate an
application, its dependencies, libraries, and even its runtime into a single
package. Kubernetes took this a step further, providing a framework to
run distributed systems resiliently. 
92
Part VII: Introduction to Kubernetes and Overview (Day 38)
Shubham Londhe
Why Kubernetes? 
Microservices: Kubernetes supports a microservices architecture,
enhancing the maintainability and scalability of applications. 
Portability: Whether you're using public, private, or hybrid clouds,
Kubernetes works everywhere. 
Self-Healing: It automatically replaces and reschedules containers from
failed nodes. 
Automated Rollouts & Rollbacks: Manage the life cycle of containerized
apps without any downtime. 


***

## Page 99

Once your cluster is up and running, it's time to familiarize yourself with some
basic kubectl commands. The ability to interact and navigate your cluster
efficiently is crucial. 
93
Shubham Londhe
Check Cluster Info: kubectl cluster-info 
View Nodes: kubectl get nodes 
Inspect Cluster Resources: kubectl describe <resource-type>
<resource-name> 
Deploying an App: kubectl create deployment <name> --image=
<image-name> 
Tasks/Exercises: 
❖ Use a simple Dockerized application. 
❖ Create a deployment using kubectl create deployment <name> --image=<image-name>. 
❖ Expose the deployment with kubectl expose deployment <name> --type=LoadBalancer
--port=80. 
1. Your First Deployment: 
❖ Scale your deployment with kubectl scale deployment <name> --replicas=3. 
❖ Update the image or configuration of your deployment and observe Kubernetes 
rolling out the change without downtime. 
2. Scaling and Updating: 
Kubernetes Official Documentation: A comprehensive
guide that covers everything about Kubernetes, is
available here.
Minikube: A tool that lets you run Kubernetes
locally. Find its installation guide here. 
RESOURCES & READINGS
You'll notice multiple instances (pods) of your application running. With just one
command, Kubernetes ensured that three instances of your app were operational. 
It's these practical demonstrations that showcase the power and simplicity of
Kubernetes. As we progress, we'll delve deeper into more advanced topics and
applications. 
Part VII: Introduction to Kubernetes and Overview (Day 38)


***

## Page 100

At the heart of Kubernetes lies its intricate yet flexible architecture.
Understanding this architecture is foundational for anyone seeking to master
Kubernetes. 
DAY 39
❖ Master and Node. 
❖ Master Components.
❖ Node Components.
Kubernetes and Its Overview Contd...
94
Shubham Londhe
Master and Node: 
Kubernetes follows a master-slave architecture. The Master is responsible for
managing the Kubernetes cluster, and the Nodes are the worker machines
where the containers run. 
Master: Manages, plans, schedules, and monitors nodes. 
Node: The worker machine in Kubernetes, which can be a VM or a physical
machine. 
Part VII: Kubernetes and Its Overview Contd... (Day 39)


***

## Page 101

kube-apiserver: Acts as the front-end of the control plane. All administrative
tasks are communicated through the API server. 
etcd: Consistent and highly-available key-value store used to store all cluster
data. 
kube-scheduler: Watches for newly created pods and assigns them to nodes
based on factors like resource requirements, constraints, and affinities. 
kube-controller-manager: Governs controllers ensuring the desired state of
the system. 
cloud-controller-manager: Interfaces with the underlying cloud providers. 
95
Shubham Londhe
Master Components: 
kubelet: Ensures the containers are running in a pod. 
kube-proxy: Maintains the network rules, ensuring communication to pod
containers network-wise. 
Container runtime: Software responsible for running containers, like Docker
or containerd.
Node Components: 
You decide to deploy an application. 
kubectl sends the deployment request to the kube-apiserver in the Master. 
Master schedules the deployment to specific Nodes. 
Nodes pull the container image from a registry and run the application in a
container. 
Through kube-proxy and networking rules, your application is accessible and
communicates with other apps in the cluster. 
With the components understood, let's visually imagine the workflow: 
Tasks/Exercises: 
❖ Use kubectl get nodes to see all the nodes in your cluster.
❖ Describe a node in detail using kubectl describe node <node-name>. 
1. Cluster Inspection: 
❖ Try to access the API server using curl. Remember, by default, most Kubernetes
clusters will have the API server exposed on https://<master-ip>:6443 
2. Exploring API Server: 
❖ Install and use a Kubernetes dashboard like Kubernetes Dashboard or Lens. It
provides a visual interface to understand and manage your cluster components. 
3. Visualising Components: 
Part VII: Kubernetes and Its Overview Contd... (Day 39)


***

## Page 102

96
Shubham Londhe
Kubernetes Components: Understand in detail about
each component from the official Kubernetes
documentation. 
Kubernetes Architecture Explained: A comprehensive
article that breaks down the architecture. 
RESOURCES & READINGS
Part VII: Kubernetes and Its Overview Contd... (Day 39)


***

## Page 103

DAY 40
❖ Introduction. 
❖ Namespaces.
❖ Pods.
Understanding Namespaces and Pods in Kubernetes 
Introduction: 
In Kubernetes, organizing and isolating resources is a paramount concern,
especially in environments where multiple teams or projects share the
same cluster. Enter Namespaces and Pods - two fundamental concepts
that help in achieving this isolation and organization. 
97
Shubham Londhe
Namespaces:
Definition: A Kubernetes Namespace provides a way to divide cluster
resources between multiple users. 
1.
Use Cases: They are widely used in environments with many users spread
across multiple teams or projects. For example, you can have a
development, testing, and production namespace. 
2.
Resource Sharing and Isolation: Namespaces help in isolating the
resources and services for specific applications or teams, ensuring a
cleaner and more manageable environment. 
3.
Quotas and Limits: Administrators can allocate resources and set quotas
on a per-namespace basis, helping in resource management. 
4.
Working with Namespaces: Understand how to create, delete, and
manage namespaces, and how to deploy resources into specific
namespaces. 
5.
Pods:
Definition: The smallest deployable units in Kubernetes, Pods represent a single
instance of a running process in a cluster.
Why Not Just Containers?: While containers are the smallest units of computing,
Pods are used because they provide a higher level of abstraction, including
shared networking and storage for the containers inside. 
Part VII: Understanding Namespaces and Pods in Kubernetes (Day 40)


***

## Page 104

Pod Lifecycles: Understand the various states a Pod can be in, and what lifecycle
hooks are available for you to intervene at crucial moments. 
Multi-container Pods: Learn when and why you might want to run more than one
container in a Pod. 
Resource Requests and Limits: Set and manage CPU and memory (RAM)
requests and limits for your Pods. 
98
Shubham Londhe
Tasks/Exercises: 
❖ Create a new namespace and switch between different namespaces. 
❖ Deploy a simple application in a specific namespace.
❖ Set a resource quota for a namespace. 
1. Exploring Namespaces: 
❖ Deploy a Pod running a simple application. 
❖ Experiment with multi-container Pods: create a Pod that runs two containers. 
❖ Set resource requests and limits for a Pod and observe how Kubernetes schedules
and manages the Pod’s resources. 
2. Playing with Pods: 
❖ Delete the Pods and Namespaces you created, ensuring a clean state. 
3. Clean Up:
Understanding Namespaces and Pods is like learning
the alphabets of Kubernetes. They lay the foundation
for deploying, managing, and scaling applications.
By mastering these concepts, you ensure that your
Kubernetes journey is built on solid ground. 
NOTE
Part VII: Understanding Namespaces and Pods in Kubernetes (Day 40)


***

## Page 105

DAY 41
❖ Deployments.
❖ Services.
❖ Networking.
Deployments, Services, and Networking in Kubernetes 
99
Shubham Londhe
Deployments: 
Deployments are a higher-level concept that manages the desired state for your
Pods. It ensures that the cluster maintains the desired state in terms of replicas,
updates, and more. 
YAML Manifest: Deployments are typically declared using a YAML file that
specifies the desired state. 
Scaling & Rolling Updates: You can easily scale the number of replicas or
perform rolling updates without downtime. 
One of the major strengths of Kubernetes is its ability to manage and orchestrate
container deployments. Once you have a containerized application, Kubernetes
makes it relatively easy to deploy, scale, and manage its lifecycle. But to leverage
these capabilities, it's essential to understand some key Kubernetes objects and
concepts. 
Services: 
While pods come and go, Services are a stable interface to connect with them.
They abstract the way to access Pods and provide load balancing, service
discovery, and more. 
Types: ClusterIP (default, internal), NodePort (exposes service on each Node's
IP), LoadBalancer (integrates with cloud provider's load balancers),
ExternalName (maps service to contents of externalName field). 
Networking: 
Kubernetes is all about connecting containers and services, and for that,
networking is crucial. 
Part VII: Deployments, Services, and Networking in Kubernetes (Day 41)


***

## Page 106

Pod Networking: Every Pod gets its IP address, ensuring seamless
communication between pods without NAT. 
Service Networking: Service IPs are stable and are decoupled from Pods,
ensuring the application is always accessible. 
Network Policies: Define how pods communicate with each other and other
network endpoints. 
Only YAML Tutorial you need as a DevOps Engineer // Project Included Bootc... 
You will be running into a lot of manifest files/ aka yaml files so clear your
understanding about it before moving forward 
100
Shubham Londhe
Tasks/Exercises: 
❖ Use a sample app Docker image. 
❖ Write a deployment YAML manifest with a defined number of replicas. 
❖ Use kubectl apply -f <your-deployment-file.yaml> to create the deployment. 
❖ Observe the pods being created. 
1. Creating a Deployment: 
❖ Create a service to expose the deployment using kubectl expose deployment
<deployment-name> --type=LoadBalancer --port=80. 
❖ Access the application using the LoadBalancer URL/IP. 
2. Exposing the Deployment: 
❖ Use a tool like kube-scan to assess the risk in your Kubernetes environment. 
❖ Create a simple network policy to restrict traffic between two different
deployments. 
3. Experiment with Network Policies: 
Understanding Kubernetes Objects: A guide on
Kubernetes objects from the official documentation.
Kubernetes Networking: A deeper dive into Kubernetes
networking principles. 
RESOURCES & READINGS
Part VII: Deployments, Services, and Networking in Kubernetes (Day 41)


***

## Page 107

101
Shubham Londhe
Having a grasp on Deployments, Services, and
Networking is foundational in your Kubernetes
journey. These are the day-to-day concepts you'll
regularly interact with, ensuring your applications
are running smoothly, are accessible, and have
robust networking in place. 
NOTE
Part VII: Deployments, Services, and Networking in Kubernetes (Day 41)


***

## Page 108

DAY 42
❖ Introduction.
❖ ConfigMaps.
❖ Secrets.
Kubernetes ConfigMaps and Secrets 
102
Shubham Londhe
Introduction : 
In a dynamic environment like Kubernetes, hardcoding configuration
information or sensitive data directly into container images can be
problematic. This is where ConfigMaps and Secrets come into play. They
allow for a more dynamic and secure approach to managing environmental
information and sensitive data. 
ConfigMaps :
ConfigMaps allows you to decouple configuration artifacts from image content to
keep containerized applications portable. They provide a way to store non-
confidential data in key-value pairs. 
Uses: Command line arguments, environment variables, config files, etc. 
Creation: Can be created from files, directories, or literal key-value pairs. 
Secrets: 
Secrets are similar to ConfigMaps, but specifically intended to hold confidential
data, perhaps passwords or API keys. 
Encoding: Secrets are stored as Base64 encoded strings in Kubernetes. 
Volume or Env: They can be mounted as data volumes or be exposed as 
environment variables to be used by a pod. 
Limitation: Secrets are not encrypted by default, but only encoded. 
Best Practices: A great article about the best practices when using Secrets.
Part VII: Kubernetes ConfigMaps and Secrets (Day 42)


***

## Page 109

103
Shubham Londhe
Tasks/Exercises: 
❖ Create a sample application that requires external config.
❖ Define a ConfigMap with necessary configurations.
❖ Mount this ConfigMap in a pod and observe the application behavior. 
1. Creating a ConfigMap: 
❖ Simulate an application that requires a password.
❖ Store this password in a Kubernetes secret. 
❖ Create a pod that uses this secret and observe how the application accesses this
password. 
2. Using Secrets: 
❖ Instead of environment variables, mount the secret data as a volume in a pod.
This method can be more secure than exposing data through environment variables. 
3. Secrets via Volumes:
We understand that the Kubernetes journey can
sometimes feel overwhelming, especially with the
plethora of concepts and tasks at hand. Remember,
it's okay to feel a bit swamped. If today's tasks
feel too challenging, consider this alternative
approach: 
NOTE
Part VII: Kubernetes ConfigMaps and Secrets (Day 42)


***

## Page 110

104
Shubham Londhe
Read & Understand: Instead of diving straight
into the tasks, take a moment to read and grasp
the concepts. Sometimes, just understanding the
theory can provide a solid foundation. 
1.
Document Your Learning: As you progress, jot down
key points, insights, or even areas of confusion.
This documentation will be invaluable for your
future reference. 
2.
Share Your Knowledge: Consider writing a blog
post about ConfigMaps and Secrets in Kubernetes.
Writing not only solidifies your understanding
but also helps the community. 
3.
Regardless of how deep you dive today, remember that
every step forward is progress. Take your time, and
approach your learning journey at a pace that's
comfortable for you. 
CONTD...
Part VII: Kubernetes ConfigMaps and Secrets (Day 42)


***

## Page 111

DAY 43
❖ Introduction.
❖ Understanding Kubernetes Volumes.
❖ Persistent Volumes (PV).
❖ Persistent Volume Claims (PVC).
❖ StorageClasses. 
❖ Volume Snapshots and Cloning.
❖ Access Modes and Capacity.
Persistent Storage in Kubernetes - Volumes and
Persistent Volume Claims 
105
Shubham Londhe
1. Understanding Kubernetes Volumes 
Life cycle of a volume: Understand when and how a volume is created,
attached to a Pod, and what happens when the Pod or the Node dies. 
Types of volumes: Kubernetes supports several types of volumes. Learn
about emptyDir which gets created when a Pod is assigned to a Node and
deleted once the Pod dies; hostPath that mounts a file or directory from the
Node's filesystem; and others like awsElasticBlockStore, nfs, etc. 
Introduction : 
In the ephemeral world of containers, data persistence is a topic of great
significance. When containers are destroyed or restarted, the data within
them is lost by default. But applications often need to retain data across
container restarts, upgrades, or even node failures. In Kubernetes, the
abstraction for storage is achieved using Volumes and Persistent Volumes. 
2. Persistent Volumes (PV): 
What are PVs?: Physical storage units, which could be an NFS share, a
Google Cloud Persistent Disk, or an AWS EBS volume. 
Provisioning: Understand static (pre-provisioned) vs dynamic provisioning
(on-the-fly). 
Reclaim Policies: Know what happens to a PV after a PVC is deleted. 
Part VII: Persistent Storage in Kubernetes... (Day 43)


***

## Page 112

106
Shubham Londhe
3. Persistent Volume Claims (PVC): 
Requesting storage: PVCs let Pods request specific sizes and access modes
from PV resources. 
Binding: Discover how PVCs bind to PVs, and why not all PVs can be bound
to all PVCs. 
Introduction : 
In the ephemeral world of containers, data persistence is a topic of great
significance. When containers are destroyed or restarted, the data within
them is lost by default. But applications often need to retain data across
container restarts, upgrades, or even node failures. In Kubernetes, the
abstraction for storage is achieved using Volumes and Persistent Volumes. 
4. StorageClasses: 
Provisioning storage: Enables dynamic provisioning of storage based on a
predefined template. 
Types of Storage Classes: Local ephemeral storage, remote persistent
storage, etc. 
5. Volume Snapshots and Cloning: 
Snapshots: Learn how to capture the point-in-time copy of a PV. 
Cloning: Understand creating duplicate volumes from snapshots for scaling
or backup. 
6. Access Modes and Capacity: 
Modes: Delve into the permissions of who can read/write and how many
can access: ReadWriteOnce, ReadOnlyMany, ReadWriteMany. 
Requests and Limits: Define how much storage a Pod can use and how to
scale resources as needed. 
Kubernetes Official Documentation on Storage
RESOURCES & READINGS
Part VII: Persistent Storage in Kubernetes... (Day 43)


***

## Page 113

DAY 44
❖ Introduction.
❖ Understanding StatefulSets.
❖ Pod Identity.
❖ Storage in StatefulSets.
❖ Scaling with StatefulSets. 
❖ Updates and Rollbacks.
❖ Stable Network ID.
StatefulSets - Managing Stateful Applications in
Kubernetes 
107
Shubham Londhe
Understanding StatefulSets: 
Think of StatefulSets as meticulous planners in a chaotic world. Unlike their
cousins, Deployments, StatefulSets ensure that Pods are unique and have an
order. They’re like the conductors of a stateful orchestra, ensuring each
musician plays their part right. 
Introduction : 
Most applications used in Kubernetes are stateless, implying they can be
destroyed and recreated without data loss. However, certain applications,
like databases, require a maintained state. StatefulSets are the Kubernetes
solution for deploying and scaling stateful applications. 
Pod Identity:
Every Pod in a StatefulSet isn’t just another face in the crowd. It possesses a
stable and unique identity, a signature if you will. This means each Pod gets a
special name that sticks and a stable hostname, adding to its unique charm
in the Kubernetes ecosystem. 
Storage in StatefulSets:
Ah, the treasuries of Kubernetes! With StatefulSets, each Pod gets its own
chest of gold – a Persistent Volume Claim (PVC). Moreover, these PVCs can
be linked with different kinds of treasures, thanks to the diverse storage
classes. 
Part VII: StatefulSets - Managing Stateful Applications... (Day 44)


***

## Page 114

108
Shubham Londhe
Updates and Rollbacks: 
Change is the only constant, and StatefulSets embrace it. They allow the
stateful applications to adapt, change, and even revert to their past selves
with rolling updates and rollbacks. It's like a dance, step by step, ensuring
continuity. 
Scaling with StatefulSets: 
The growth of kingdoms is predictable with StatefulSets. When you wish to
expand your reign, they scale up, and when you wish to contract, they scale
down. But always in order, with a touch of grace, ensuring no Pod, no data is
ever harmed in the process. 
Pod Identity:
Every Pod in a StatefulSet isn’t just another face in the crowd. It possesses a
stable and unique identity, a signature if you will. This means each Pod gets a
special name that sticks and a stable hostname, adding to its unique charm
in the Kubernetes ecosystem. 
Stable Network ID: 
In the grand ballroom of Kubernetes, every Pod of a StatefulSet has its own
signature tune, its DNS. Derived from the stateful set's name, this tune never
changes, making it a reliable point of contact in a dynamic environment. 
Tasks/Exercises: 
❖ Using a sample database application like MongoDB, create a StatefulSet. Notice
the order of creation and termination of Pods. 
1. Create a StatefulSet: 
❖ Increase or decrease the replicas and observe the scaling order. 
2. Scale the StatefulSet: 
❖ Modify the StatefulSet and witness a rolling update. Try rolling it back to a
previous configuration. 
3. Rolling Update:  
❖ Delete a Pod in the StatefulSet and observe how, when it's recreated, the data
remains persistent. 
4. Data Persistence:  
Part VII: StatefulSets - Managing Stateful Applications... (Day 44)


***

## Page 115

109
Shubham Londhe
❖ Set up a multi-node database cluster using
StatefulSets. Simulate a node failure and observe
the automatic failover process. 
BONUS TASK
StatefulSets are pivotal when you're managing
databases or any other stateful application in
Kubernetes. They ensure data isn't lost during
scaling, updates, or when Pods are rescheduled.
Understanding StatefulSets is essential for anyone
aiming to run a reliable stateful service in
Kubernetes. 
NOTE
Kubernetes StatefulSet - What is it, Examples & Best
Practices
RESOURCES
Part VII: StatefulSets - Managing Stateful Applications... (Day 44)


***

## Page 116

DAY 45
❖ Introduction.
❖ Role-Based Access Control (RBAC).
❖ Network Policies.
❖ Securing API Server.
❖ Pod Security. 
❖ Secrets Management.
❖ Node Security.
❖ Cluster Network Security.
❖ Auditing and Logging.
Kubernetes Security Best Practices - Keeping the
Cluster Secure 
110
Shubham Londhe
1. Role-Based Access Control (RBAC): 
In a kingdom, not everyone should have access to the royal treasury. Similarly,
in Kubernetes, RBAC determines who can access what within the cluster. It’s
the gatekeeper, ensuring each subject (or user) gets only the privileges they
require. 
2. Network Policies: 
Just as a city would have walls and checkpoints, Network Policies are the
barriers in Kubernetes, dictating which pods can communicate with others.
It’s the art of making sure that even if an intruder sneaks in, they can’t just
wander everywhere. 
Introduction : 
As you venture deeper into the Kubernetes realm, it's crucial to understand
that with great power comes great responsibility. The orchestrator is potent,
but, like any system, it's vulnerable if not adequately safeguarded. Today,
we'll shine our torch on Kubernetes security, ensuring that your clusters
remain an impregnable fortress. 
3. Securing API Server: 
The API server is the main entrance to the Kubernetes control plane. Like the
gates of a fortress, it must be well-guarded. This topic will delve into flags
and configurations that harden the API server against malicious users. 
Part VII: Kubernetes Security Best Practices... (Day 45)


***

## Page 117

111
Shubham Londhe
5. Secrets Management: 
Secrets in Kubernetes are like the hidden scrolls of ancient magic. They hold
sensitive data and must be protected. Here, we'll learn about encoding,
encrypting, and efficiently managing these secrets. 
4. Pod Security: 
Imagine having an invincible knight, but his armor has a chink. That’s precisely
what an insecure Pod might be like. This section emphasizes Pod security
policies and best practices, ensuring each Pod is an armored titan in its own
right. 
6. Node Security: 
The Nodes are the land on which your Kubernetes kingdom stands. They must
be protected from invaders. This topic will explore how to secure nodes,
ensuring they remain an unyielding bedrock for your applications. 
7. Cluster Network Security: 
A well-organized traffic system ensures that only the right kind of traffic
moves around. By securing the cluster network, you ensure a smooth, safe
passage for your data, preventing any unwanted detours or invasions. 
8. Auditing and Logging: 
The scholars and historians of the Kubernetes kingdom! Auditing and logging
help keep track of who did what, allowing you to trace, monitor, and, if
needed, rectify any changes in the cluster. 
Tasks/Exercises: 
❖ Set up Role-Based Access Control for your cluster. Define a role that allows
reading pods in a particular namespace and assign this role to a user. Test to
ensure the user can't access resources beyond their granted permissions. 
1. Configure RBAC: 
❖ Define a network policy that allows traffic only from a specific pod. Deploy two
pods and test to ensure only one can communicate based on your policy. 
2. Implement Network Policies: 
Part VII: Kubernetes Security Best Practices... (Day 45)


***

## Page 118

112
Shubham Londhe
Tasks/Exercises: 
❖ If you have a local cluster or access to cluster configuration, ensure you've
set up the API server with secure flags. Refer to the official Kubernetes
documentation for guidelines. 
3. Secure Your API Server: 
❖ Create a secret and access it from a pod. Further, research about encrypting
secrets at rest and set it up for your cluster.  
4. Explore Secrets: 
❖ Harden a node in your cluster. This might involve setting up firewalls, ensuring
only necessary ports are open, or even updating software to the latest versions.
5. Node Hardening: 
❖ Set up logging and monitoring for your Kubernetes cluster. Use tools like
Prometheus and Grafana or ELK stack to visualize cluster activities.
6. Audit Your Cluster: 
RESOURCES
Kubernetes Official Documentation on Security. 
Blog on Kubernetes Best Security Practices.
Part VII: Kubernetes Security Best Practices... (Day 45)


***

## Page 119

DAY 46
❖ What is helm?
❖ How Does Helm Work?
❖ Charts, Templates, Values, Installation, Deployment, Upgrade and Rollback, 
❖ Dependency Management.
❖ Why is Helm Useful?
❖ Helm Installation. 
❖ Important Helm Commands.
❖ Example to create helm charts.
Helm: The Kubernetes Package Manager
113
Shubham Londhe
What is helm? 
Helm is a package manager for Kubernetes. It helps you manage, deploy,
and upgrade complex applications on a Kubernetes cluster.
In simpler terms, if you think of a Kubernetes cluster like a big computer that
can run lots of programs, Helm is like a special tool that makes it easy to
install and manage those programs. It provides a way to package up all the
things needed to run an application, like the code, settings, and other
important stuff, and then easily install it onto a Kubernetes cluster. 
This is really handy because in Kubernetes, setting up and managing
applications can be a bit like solving a puzzle. Helm helps make that process
much smoother and faster. It's widely used in the world of cloud computing
and helps developers work with Kubernetes more efficiently.  
How Does Helm Work? 
Helm works by using something called "charts" to manage applications on a
Kubernetes cluster. 
Charts:
A chart is like a special package that contains all the things needed to run an
application on Kubernetes. It's a bit like a box of LEGO bricks with
instructions to build something cool. In a Helm chart, you'll find things like the
code for the application, its settings, and any other important information. 
Part VII: Helm: The Kubernetes Package Manager (Day 46)


***

## Page 120

114
Part VI: Scaling Jenkins: Master-Agent Architecture (Day 37)
Shubham Londhe
Values: 
When you're installing a chart, you can give it some special instructions, like
what name to use or what settings to apply. These instructions are called
"values". It's like telling a robot exactly how you want your LEGO spaceship to
look. 
Templates: 
Inside a chart, there are templates. These are like placeholders that get filled
in with specific information when you install the chart. It's a bit like a cake
recipe with spaces for you to write in the type of cake you want to make. 
Installation: 
When you tell Helm to install a chart, it takes the templates and fills in the
specific details from your instructions (values). This creates a unique version
of the application, tailored to your preferences. 
Deployment: 
Helm then uses these unique versions of applications to deploy them onto
your Kubernetes cluster. It's like placing your finished LEGO spaceship into a
launch pad to send it into space. 
Upgrade and Rollback:
If you want to make changes or update your application, Helm can help with
that too. It can upgrade your application to a newer version, or even roll it
back to a previous version if something goes wrong. It's like upgrading your
LEGO spaceship with cooler features or going back to a previous design. 
Dependency Management: 
Sometimes, applications rely on other smaller programs or libraries. Helm can
manage these dependencies for you, making sure everything the application
needs is available. 
Why is Helm Useful? 
Helm is super useful because it makes working with Kubernetes much easier,
especially when dealing with complex applications. Let us understand how Helm
makes working easier.


***

## Page 121

115
Part VI: Scaling Jenkins: Master-Agent Architecture (Day 37)
Shubham Londhe
Easy Installation: Imagine you have a really cool computer game, but setting
it up can be a bit tricky. Helm makes it as easy as clicking a button to install
and run applications on Kubernetes. It saves a lot of time and effort. 
Reusability with Charts: Helm uses something called "charts" which are like
special packages for applications. These charts can be shared and reused by
others. It's like having a library of pre-made LEGO sets for building different
things. 
Consistency: Helm ensures that applications are installed the same way
every time. This is really important because it means you don't have to worry
about things working differently on different computers or servers. 
Simplifies Complex Configurations: Some applications need lots of
settings and configurations to run just right. Helm handles all of this for you, so
you don't have to worry about getting lost in the details. 
Easy Updates and Rollbacks: If you want to add new features or fix
problems with an application, Helm can help you do it smoothly. It's like having
a magical way to upgrade your computer programs without any fuss. 
Dependency Management: Sometimes, applications rely on other smaller
programs or libraries. Helm takes care of managing these dependencies, so
you don't have to worry about it. 
Helps Manage Stateful Applications: As we discussed earlier, some
applications need to remember things even if they're turned off. Helm helps
manage these "stateful" applications, like databases, making sure they work
smoothly. 
Community and Support: There's a big community of people who use and
contribute to Helm. This means you have lots of resources, like guides, tutorials,
and forums, to help you out if you run into any issues. 
Helm Installation: 
For installation, refer the below link, 
https://github.com/LondheShubham153/kubestarter/tree/main/exampl
es/helm 


***

## Page 122

116
Part VI: Scaling Jenkins: Master-Agent Architecture (Day 37)
Shubham Londhe
Important Helm Commands: 
helm create [CHART]: Scaffold a new Helm chart. 
helm package [CHART]: Package the chart into a chart archive. 
helm template [CHART]: To check what all things helm is going to deploy on
your cluster. 
helm install [NAME] [CHART]: Install a Helm chart. 
helm upgrade [NAME] [CHART]: Upgrade an installed Helm chart. 
helm uninstall [NAME]: Uninstall an installed Helm chart. 
helm list: List all installed Helm charts. 
helm rollback [NAME] [REVISION]: Roll back a release to a specific revision. 
Example to create helm charts: 
1. Installing a Chart: 
To install a chart, you use the helm install command followed by the name you
want to give your release and the name of the chart. Here's an example: 
This command installs the Nginx Ingress Controller chart from the stable repository. 
-> helm install my-nginx stable/nginx-ingress
2. List Installed Releases: 
To see what releases are installed, you can use the helm list command: 
-> helm list 
3. Upgrade a Release: 
If you want to update your application to a newer version, you can use the helm
upgrade command. For example, let's say you've installed a web app and a new
version is available: 
 -> helm upgrade my-nginx-server
4. Rollback to Previous Version: 
If you encounter issues after an upgrade, you can rollback to the previous version: 
-> helm rollback my-nginx-server 1
5. Uninstall a Release: 
To remove a release, you can use the helm uninstall command: 
->  helm uninstall my-nginx
This command rolls back the release my-web-app to version 1. 


***

## Page 123

117
Part VI: Scaling Jenkins: Master-Agent Architecture (Day 37)
Shubham Londhe
6. Creating Your Own Chart: 
You can also create your own charts to package and deploy applications. Helm
provides a command to generate a new chart: 
This creates a new directory called my-chart with the basic structure of a Helm
chart. 
This command searches the stable repository for available charts. 
-> helm create my-chart
7. Installing a Chart You've Created: 
Once you've created your own chart, you can install it just like any other chart: 
->  helm install my-release ./my-chart
8. Search for Charts: 
You can search for available charts using the helm search command: 
 ->  helm search repo stable
9. Updating Repositories: 
You can update the list of available charts from repositories with: 
->  helm repo update
This ensures you have the most up-to-date information. 
Tasks/Exercises: 
❖ Create a Helm chart for a two-tier application (e.g., microservices with backend
and database layers).
RESOURCES
Helm | Docs 
HELM Packaging of Two-Tier Applications for DevOps
Engineers


***

## Page 124

A NOTE TO THE AUDACIOUS LEARNERS
Some of the vital areas we haven't fully
delved into, but are incredibly pivotal
to mastering Kubernetes, include: 
As we journey deeper into the heart of Kubernetes, it's vital to recognize its
vastness. Kubernetes isn't just a tool or a system; it's an entire ecosystem that
encompasses a myriad of concepts, features, and applications. We've
touched upon many facets of this orchestrator, but there's always more
lurking around the corner. 
While our journey thus far has been enriching, remember that in the world of
Kubernetes, knowledge is an ongoing pursuit. It's less about knowing
everything and more about understanding the core ideas and knowing
where and how to expand your horizons. 
Ingress Controllers and Resources: Beyond simple Service types, Ingress
offers fine-grained control over external access to services in your cluster. It’s
the doorway to your applications and warrants a deep dive. 
1.
Probes (Readiness and Liveness): Probes are Kubernetes' way of ensuring your
applications are not just running, but are also ready to serve requests or are
alive and kicking. They're akin to a doctor's regular health check-ups for your
pods. 
2.
Scaling: As demands surge, your applications should scale to meet them.
Kubernetes offers both manual scaling and auto-scaling, ensuring your apps can
handle the crowd. 
3.
Horizontal Pod Autoscaling & Cluster Autoscaling: While one scales your
pods based on specific metrics, the other scales your cluster nodes. Both are
pivotal in maintaining a responsive and healthy Kubernetes environment. 
4.
Custom Resource Definitions (CRDs): As you grow with Kubernetes, you'll find
scenarios where the built-in resources aren’t enough. That’s where CRDs come
in, allowing you to define your own resources. 
5.
Service Mesh (like Istio): This provides a way to easily manage, secure, and
observe the communication between microservices in your cluster. 
6.
So, even if you decide to take a break after our immersive dive, I urge you to
keep the spirit of inquiry alive. Stay curious, keep exploring, and remember
that in the realm of Kubernetes, every day is an opportunity to learn
something new. 
118


***

## Page 125

ENDING OF THE PART ONE 


***

## Page 126

STARTING OF THE PART TWO 


***

## Page 127

119
PART 8
Getting Started with
AWS Basics
Congratulations!!!! you have come so far. Don't let your
excuses break your consistency. Let's begin our new Journey
with Cloud. By this time you have created multiple EC2
instances, if not let's begin the journey:


***

## Page 128

DAY 47
❖ AWS.
❖ IAM.
❖ Tasks.
❖ User Data in AWS.
❖ Tasks.
Getting Started with AWS Basics
120
Shubham Londhe
AWS:
Amazon Web Services is one of the most popular Cloud Provider that has
free tier too for students and Cloud enthutiasts for their Handson while
learning (Create your free account today to explore more on it).
Part VIII: Getting Started with AWS Basics (Day 47)
IAM:
AWS Identity and Access Management (IAM) is a web service that helps you
securely control access to AWS resources. With IAM, you can centrally
manage permissions that control which AWS resources users can access. You
use IAM to control who is authenticated (signed in) and authorized (has
permissions) to use resources.
Tasks/Exercises: 
❖ Create an IAM user with username of your own wish and grant EC2 Access.
❖ Launch your Linux instance through the IAM user that you created now and install
jenkins and docker on your machine via single Shell Script.
1. Task: 
❖ In this task you need to prepare a DevOps team of Avengers. Create 3 IAM users
of Avengers and assign them to devops groups with IAM policy.
2. Task: 


***

## Page 129

121
Part VIII: Getting Started with AWS Basics (Day 47)
Shubham Londhe
User Data in AWS:
When you launch an instance in Amazon EC2, you have the option of passing
user data to the instance that can be used to perform common automated
configuration tasks and even run scripts after the instance starts. You can
pass two types of user data to Amazon EC2: shell scripts and cloud-init
directives.
You can also pass this data into the launch instance wizard as plain text, as a
file (this is useful for launching instances using the command line tools), or as
base64-encoded text (for API calls).
This will save time and manual effort every time you launch an instance and
want to install any application on it like Apache, docker, Jenkins, etc
Tasks/Exercises: 
❖ Launch EC2 instance with already installed Jenkins on it. Once server shows up
in console, hit the IP address in browser and you Jenkins page should be visible.
❖ Take screenshot of Userdata and Jenkins page, this will verify the task
completion.
1. Task: 
❖ Read more on IAM Roles and explain the IAM Users, Groups, and Roles in your own
terms.
❖ Create three Roles named: DevOps-User, Test-User and Admin.
2. Task: 
RESOURCES
AWS Resource for more further details read from here
To get to know IAM more deeply Click Here!!


***

## Page 130

DAY 48
❖ Automation in EC2.
❖ Launch template in AWS EC2.
❖ Instance Types.
❖ AMI.
❖ Tasks.
AWS EC2 Automation 
122
Shubham Londhe
Automation in EC2:
Amazon EC2 or Amazon Elastic Compute Cloud can give you secure,
reliable, high-performance, and cost-effective computing infrastructure to
meet demanding business needs.
Also, if you know a few things, you can automate many things.
Part VIII: AWS EC2 Automation (Day 48)
Launch template in AWS EC2:
You can make a launch template with the configuration information you need
to start an instance. You can save launch parameters in launch templates so
you don't have to type them in every time you start a new instance.
For example, a launch template can have the AMI ID, instance type, and
network settings that you usually use to launch instances.
You can tell the Amazon EC2 console to use a certain launch template when
you start an instance.
Instance Types:
Amazon EC2 has a large number of instance types that are optimised for
different uses. The different combinations of CPU, memory, storage and
networking capacity in instance types give you the freedom to choose the
right mix of resources for your apps. Each instance type comes with one or
more instance sizes, so you can adjust your resources to meet the needs of
the workload you want to run.
AMI:
An Amazon Machine Image (AMI) is an image that AWS supports and keeps
up to date. It contains the information needed to start an instance. When you
launch an instance, you must choose an AMI. When you need multiple
instances with the same configuration, you can launch them from a single
AMI.


***

## Page 131

123
Part VIII: AWS EC2 Automation (Day 48)
Shubham Londhe
Tasks/Exercises: 
❖ Create a launch template with Amazon Linux 2 AMI and t2.micro instance type with
Jenkins and Docker setup (You can use the Day 39 User data script for installing
the required tools.
❖ Create 3 Instances using Launch Template, there must be an option that shows
number of instances to be launched ,can you find it? :)
❖ You can go one step ahead and create an auto-scaling group, sounds tough?
Check this out
Tasks: 
RESOURCES
Automation in EC2 Read from here
Templates in AWS EC2 Read more from here
Instance Types Read from here


***

## Page 132

DAY 49
❖ What is Load Balancing?
❖ Elastic Load Balancing.
❖ Tasks.
Setting up an Application Load Balancer with AWS EC2
124
Shubham Londhe
What is Load Balancing?
Load balancing is the distribution of workloads across multiple servers to
ensure consistent and optimal resource utilization. It is an essential aspect of
any large-scale and scalable computing system, as it helps you to improve
the reliability and performance of your applications.
Hi, I hope you had a great day yesterday learning about the launch template
and instances in EC2. Today, we are going to dive into one of the most
important concepts in EC2: Load Balancing.
Part VIII: Setting up an Application Load Balancer... (Day 49)
Elastic Load Balancing:
Elastic Load Balancing (ELB) is a service provided by Amazon Web Services (AWS)
that automatically distributes incoming traffic across multiple EC2 instances. ELB
provides three types of load balancers:
Application Load Balancer (ALB) - operates at layer 7 of the OSI model
and is ideal for applications that require advanced routing and microservices.
Network Load Balancer (NLB) - operates at layer 4 of the OSI model and is
ideal for applications that require high throughput and low latency.
Classic Load Balancer (CLB) - operates at layer 4 of the OSI model and is
ideal for applications that require basic load balancing features.


***

## Page 133

125
Part VIII: Setting up an Application Load Balancer... (Day 49)
Shubham Londhe
Tasks/Exercises: 
❖ launch 2 EC2 instances with an Ubuntu AMI and use User Data to install the
Apache Web Server.
❖ Modify the index.html file to include your name so that when your Apache server
is hosted, it will display your name also do it for 2nd instance which include "
TrainWithShubham Community is Super Aweasome :) ".
❖ Copy the public IP address of your EC2 instances.
❖ Open a web browser and paste the public IP address into the address bar.
❖ You should see a webpage displaying information about your PHP installation.
1. Task: 
❖ Create an Application Load Balancer (ALB) in EC2 using the AWS Management
Console.
❖ Add EC2 instances which you launch in task-1 to the ALB as target groups.
❖ Verify that the ALB is working properly by checking the health status of the
target instances and testing the load balancing capabilities.
2. Task: 
RESOURCES
Elastic Load Balancing (ELB) Read more from here
Application Load Balancer (ALB) Read more from here
Network Load Balancer (NLB) Read more from here
Classic Load Balancer (CLB) Read more here


***

## Page 134

DAY 50
❖ IAM Programmatic access.
❖ AWS CLI.
❖ Tasks
❖ S3
❖ Tasks
❖ Relational Database Service
❖ Tasks
IAM, S3 Programmatic access with AWS CLI, and RDS
126
Shubham Londhe
Part VIII: IAM, S3 Programmatic access with AWS CLI, and RDS (Day 50)
IAM Programmatic access:
In order to access your AWS account from a terminal or system, you can use
AWS Access keys and AWS Secret Access keys Watch this video for more
details.
AWS CLI:
The AWS Command Line Interface (AWS CLI) is a unified tool to manage your
AWS services. With just one tool to download and configure, you can control
multiple AWS services from the command line and automate them through
scripts.
The AWS CLI v2 offers several new features including improved installers,
new configuration options such as AWS IAM Identity Center (successor to
AWS SSO), and various interactive features.
Tasks/Exercises: 
❖ Create AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY from AWS Console.
1. Task: 
❖ Setup and install AWS CLI and configure your account credentials.
2. Task: 


***

## Page 135

127
Part VIII: IAM, S3 Programmatic access with AWS CLI, and RDS (Day 50)
Shubham Londhe
S3:
Tasks/Exercises: 
❖ Launch an EC2 instance using the AWS Management Console and connect to it using
Secure Shell (SSH).
❖ Create an S3 bucket and upload a file to it using the AWS Management Console.
❖ Access the file from the EC2 instance using the AWS Command Line Interface (AWS
CLI).
Read more about S3 using aws-cli here
1. Task: 
Amazon Simple Storage Service (Amazon S3) is an object storage service
that provides a secure and scalable way to store and access data on the
cloud. It is designed for storing any kind of data, such as text files, images,
videos, backups, and more. Read more here
❖ Create a snapshot of the EC2 instance and use it to launch a new EC2 instance.
❖ Download a file from the S3 bucket using the AWS CLI.
❖ Verify that the contents of the file are the same on both EC2 instances.
Added Some Useful commands to complete the task. Click here for commands
2. Task: 
Relational Database Service:
Amazon Relational Database Service (Amazon RDS) is a collection of
managed services that makes it simple to set up, operate, and scale
databases in the cloud
Tasks/Exercises: 
❖ Create a Free tier RDS instance of MySQL
❖ Create an EC2 instance
❖ Create an IAM role with RDS access
❖ Assign the role to EC2 so that your EC2 Instance can connect with RDS
❖ Once the RDS instance is up and running, get the credentials and connect your
EC2 instance using a MySQL client.
Tasks: 


***

## Page 136

128
Part VIII: IAM, S3 Programmatic access with AWS CLI, and RDS (Day 50)
Shubham Londhe
❖ You should install mysql client on EC2, and
connect the Host and Port of RDS with this client.
Post the screenshots once your EC2 instance can
connect a MySQL server, that will be a small win for
you.
❖ Watch this video for reference.
NOTE


***

## Page 137

DAY 51
❖ What is Amazon CloudWatch?
❖ What is Amazon SNS?
❖ Tasks
Set up CloudWatch alarms and SNS topic in AWS
129
Shubham Londhe
Part VIII: Set up CloudWatch alarms and SNS topic in AWS (Day 51)
What is Amazon CloudWatch?
What is Amazon SNS?
Amazon CloudWatch monitors your Amazon Web Services (AWS) resources
and the applications you run on AWS in real-time. You can use CloudWatch
to collect and track metrics, which are variables you can measure for your
resources and applications.
Read more about Cloudwatch from the official documentation here.
Amazon Simple Notification Service is a notification service provided as part
of Amazon Web Services since 2010. It provides a low-cost infrastructure for
the mass delivery of messages, predominantly to mobile users.
Read more about it here.
Tasks/Exercises: 
❖ Create a CloudWatch alarm that monitors your billing and sends an email to you
when it reaches $2. (You can keep it for your future use)
❖ Delete your billing Alarm that you created now. (Now you also know how to delete
as well. )
Need help with Cloudwatch? Check out this official documentation for assistance.
1. Task: 
Have you ever wondered what happens if any service is charging your bill
continuously and you don't know till you lose all your pocket money?
Hahahaha, Well! we, as a responsible community, always try to make it under the
free tier, but it's good to know and set up something, which will inform you
whenever a bill touches a Threshold.


***

## Page 138

DAY 52
❖ What is ECS?
❖ Difference between EKS and ECS?
❖ Tasks.
All about ECS
130
Shubham Londhe
Part VIII: All about ECS (Day 52)
What is ECS ?
ECS (Elastic Container Service) is a fully managed container orchestration
service provided by Amazon Web Services (AWS). It allows you to run and
manage Docker containers on a cluster of virtual machines (EC2 instances)
without having to manage the underlying infrastructure.
With ECS, you can easily deploy, manage, and scale your containerized
applications using the AWS Management Console, the AWS CLI, or the API.
ECS supports both "Fargate" and "EC2 launch types", which means you can
run your containers on AWS-managed infrastructure or your own EC2
instances.
ECS also integrates with other AWS services, such as Elastic Load Balancing,
Auto Scaling, and Amazon VPC, allowing you to build scalable and highly
available applications. Additionally, ECS has support for Docker Compose
and Kubernetes, making it easy to adopt existing container workflows.
Overall
ECS is a powerful and flexible container orchestration service that can help
simplify the deployment and management of containerized applications in
AWS. 
Today will be a great learning for sure. I know many of you may not know about
the term "ECS". As you know, 90 Days Of DevOps Challange is mostly about
'learning new', let's learn then ;)


***

## Page 139

131
Part VIII: All about ECS (Day 52)
Shubham Londhe
Difference between EKS and ECS ?
EKS (Elastic Kubernetes Service) and ECS (Elastic Container Service) are both
container orchestration platforms provided by Amazon Web Services (AWS).
While both platforms allow you to run containerized applications in the AWS
cloud, there are some differences between the two.
Architecture: ECS is based on a centralized architecture, where there is a
control plane that manages the scheduling of containers on EC2 instances.
On the other hand, EKS is based on a distributed architecture, where the
Kubernetes control plane is distributed across multiple EC2 instances.
Kubernetes Support: EKS is a fully managed Kubernetes service, meaning
that it supports Kubernetes natively and allows you to run your Kubernetes
workloads on AWS without having to manage the Kubernetes control plane.
ECS, on the other hand, has its own orchestration engine and does not
support Kubernetes natively.
Scaling: EKS is designed to automatically scale your Kubernetes cluster
based on demand, whereas ECS requires you to configure scaling policies for
your tasks and services.
Flexibility: EKS provides more flexibility than ECS in terms of container
orchestration, as it allows you to customize and configure Kubernetes to meet
your specific requirements. ECS is more restrictive in terms of the options
available for container orchestration.
Community: Kubernetes has a large and active open-source community,
which means that EKS benefits from a wide range of community-driven
development and support. ECS, on the other hand, has a smaller community
and is largely driven by AWS itself.
Tasks/Exercises: 
❖ Set up ECS (Elastic Container Service) by setting up Nginx on ECS.
1. Task: 


***

## Page 140

DAY 53
❖ What is CodeCommit?
❖ Tasks.
❖ What is CodeBuild?
❖ Tasks.
 Your CI/CD pipeline on AWS - Type of project • Pt-I
132
Shubham Londhe
Part VIII: Your CI/CD pipeline on AWS - Type of project • Pt-I (Day 53)
What is CodeCommit ?
CodeCommit is a managed source control service by AWS that allows users
to store, manage, and version their source code and artifacts securely and at
scale. It supports Git, integrates with other AWS services, enables
collaboration through branch and merge workflows, and provides audit logs
and compliance reports to meet regulatory requirements and track changes.
Overall, CodeCommit provides developers with a reliable and efficient way
to manage their codebase and set up a CI/CD pipeline for their software
development projects.
What if I tell you, in next 2 days, you'll be making a CI/CD pipeline on AWS with
these tools.
CodeCommit
CodeBuild
CodeDeploy
CodePipeline
S3
Tasks/Exercises: 
❖ Set up a code repository on CodeCommit and clone it on your local.
❖ You need to setup GitCredentials in your AWS IAM.
❖ Use those credentials in your local and then clone the repository from CodeCommit
1. Task: 
❖ Add a new file from local and commit to your local branch
❖ Push the local changes to CodeCommit repository.
2. Task: 


***

## Page 141

133
Part VIII: Your CI/CD pipeline on AWS - Type of project • Pt-I (Day 53)
Shubham Londhe
On your journey of making a CI/CD pipeline on AWS with these tools, you
completed AWS CodeCommit.
Next few days you'll learn these tools/services:
CodeBuild
CodeDeploy
CodePipeline
S3
What is CodeBuild ?
AWS CodeBuild is a fully managed build service in the cloud. CodeBuild
compiles your source code, runs unit tests, and produces artifacts that are
ready to deploy. CodeBuild eliminates the need to provision, manage, and
scale your own build servers.
Tasks/Exercises: 
❖ Read about the Buildspec file for Codebuild.
❖ Create a simple index.html file in CodeCommit Repository.
❖ You have to build the index.html using the nginx server.
1. Task: 
❖ Add buildspec.yaml file to CodeCommit Repository and complete the build process.
For more details watch this video.
2. Task: 


***

## Page 142

DAY 54
❖ What is CodeDeploy?
❖ Tasks.
❖ What is CodePipeline?
❖ Tasks.
 Your CI/CD pipeline on AWS - Type of project • Pt-II
134
Shubham Londhe
Part VIII:  Your CI/CD pipeline on AWS - Type of project • Pt-II (Day 54)
What is CodeDeploy ?
AWS CodeDeploy is a deployment service that automates application
deployments to Amazon EC2 instances, on-premises instances, serverless
Lambda functions, or Amazon ECS services.
CodeDeploy can deploy application content that runs on a server and is
stored in Amazon S3 buckets, GitHub repositories, or Bitbucket repositories.
CodeDeploy can also deploy a serverless Lambda function. You do not need
to make changes to your existing code before you can use CodeDeploy.
On your journey of making a CI/CD pipeline on AWS with these tools, you
completed AWS CodeCommit & and CodeBuild.
Next few days you'll learn these tools/services:
CodeDeploy
CodePipeline
S3
Tasks/Exercises: 
❖ Read about Appspec.yaml file for CodeDeploy.
❖ Deploy index.html file on EC2 machine using nginx.
❖ You have to setup a CodeDeploy agent in order to deploy code on EC2.
1. Task: 
❖ Add appspec.yaml file to CodeCommit Repository and complete the deployment
process.
For more details watch this video.
2. Task: 


***

## Page 143

135
Part VIII: Your CI/CD pipeline on AWS - Type of project • Pt-II (Day 54)
Shubham Londhe
On your journey of making a CI/CD pipeline on AWS with these tools, you
completed AWS CodeCommit, CodeBuild & and CodeDeploy.
Finish Off in style with AWS CodePipeline
What is CodePipeline ?
CodePipeline builds, tests, and deploys your code every time there is a code
change, based on the release process models you define. Think of it as a
CI/CD Pipeline service.
Tasks/Exercises: 
❖ Create a Deployment group of Ec2 Instance.
❖ Create a CodePipeline that gets the code from CodeCommit, Builds the code using
CodeBuild, and deploys it to a Deployment Group.
For more details watch this video.
1. Task: 


***

## Page 144

136
PART 9
Understanding
Infrastructure as Code
and Configuration
Management
Throughout the lifecycle of a product, Configuration
Management (CM) ensures that the performance, functional
and physical inputs, requirements, design, and operations of
that product remain consistent.


***

## Page 145

DAY 55
❖ What's the difference bhaiyya?
❖ Tasks.
❖ What's this Ansible?
❖ Tasks.
Understanding Infrastructure as Code and Configuration
Management
137
Shubham Londhe
Part IX: Helm: Understanding Infrastructure as Code...(Day 55)
What's the difference bhaiyya?
What's this Ansible?
When it comes to the cloud, Infrastructure as Code (IaC) and Configuration
Management (CM) are inseparable. With IaC, a descriptive model is used for
infrastructure management. To name a few examples of infrastructure:
networks, virtual computers, and load balancers. Using an IaC model always
results in the same setting.
Ansible is an open-source automation tool, or platform, used for IT tasks such
as configuration management, application deployment, intraservice
orchestration, and provisioning.
Tasks/Exercises: 
❖ Read more about IaC and Config. Management Tools.
❖ Give differences on both with suitable examples.
❖ What are most commont IaC and Config management Tools?
Write a blog on this topic in the most creative way and post it on linkedIn :)
1. Task: 


***

## Page 146

138
Part IX: Helm: Understanding Infrastructure as Code...(Day 55)
Shubham Londhe
Tasks/Exercises: 
❖ Installation of Ansible on AWS EC2 (Master Node) sudo apt-add-repository
ppa:ansible/ansible sudo apt update sudo apt install ansible
❖ read more about Hosts file sudo nano /etc/ansible/hosts ansible-inventory --list
-y
1. Task: 
2. Task: 
❖ Setup 2 more EC2 instances with the same Private keys as the previous instance
(Node)
❖ Copy the private key to the master server where Ansible is setup.
❖ Try a ping command using ansible to the Nodes.
Write a blog on this topic with screenshots in the most creative way and post it on
linkedIn :)
3. Task: 


***

## Page 147

DAY 56
❖ Introduction.
❖ Tasks.
❖ Introduction.
❖ Tasks.
Understanding Ad-hoc commands in Ansible and Hands-On
139
Shubham Londhe
Part IX: Understanding Ad-hoc commands in Ansible...(Day 56)
Introduction:
Introduction:
Ansible ad hoc commands are one-liners designed to achieve a very specific
task they are like quick snippets and your compact Swiss army knife when
you want to do a quick task across multiple machines.
To put simply, Ansible ad hoc commands are one-liner Linux shell commands
and playbooks are like a shell script, a collective of many commands with
logic.
Ansible ad hoc commands come in handy when you want to perform a quick
task.
Ansible is fun, you saw in last few days how easy it is.
Let's make it fun now, by using a video explanation for Ansible.
Tasks/Exercises: 
Tasks/Exercises: 
❖ write an ansible ad hoc ping command to ping 3 servers from the inventory file.
❖ Write an ansible ad hoc command to check uptime.
❖ You can refer to this blog to understand the different examples of ad-hoc commands
and try out them, post the screenshots in a blog with an explanation.
❖ Write a Blog explanation for the ansible video.
1. Task: 
1. Task: 


***

## Page 148

DAY 57
❖ Introduction.
❖ Tasks.
❖ Introduction.
❖ Tasks.
Ansible Playbooks & Projects
140
Shubham Londhe
Part IX: Ansible Playbooks & Projects (Day 57)
Introduction:
Introduction:
Ansible playbooks run multiple tasks, assign roles, and define configurations,
deployment steps, and variables. If you’re using multiple servers, Ansible
playbooks organize the steps between the assembled machines or servers
and get them organized and running in the way the users need them to.
Consider playbooks as the equivalent of instruction manuals.
Ansible playbooks are amazing, as you learned yesterday. What if you deploy
a simple web app using ansible, sounds like a good project, right?
Tasks/Exercises: 
❖ Write an ansible playbook to create a file on a different server.
❖ Write an ansible playbook to create a new user.
❖ Write an ansible playbook to install docker on a group of servers
Watch this video to learn about ansible Playbooks
❖ Write a blog about writing Ansible playbooks with the best practices.
Let me or anyone in the community know if you face any challenges
1. Task: 
2. Task: 


***

## Page 149

141
Part IX: Ansible Playbooks & Projects (Day 57)
Shubham Londhe
Tasks/Exercises: 
❖ create 3 EC2 instances . make sure all three are created with the same key pair.
❖ Install Ansible on the host server
❖ copy the private key from local to the Host server (Ansible_host) at
(/home/ubuntu/.ssh)
❖ access the inventory file using sudo vim /etc/ansible/hosts
❖ Create a playbook to install Nginx.
❖ deploy a sample webpage using the ansible-playbook.
Read this Blog by Sandeep Singh to clear all your doubts.
Let me or anyone in the community know if you face any challenges.
1. Task: 


***

## Page 150

DAY 58
❖ Introduction.
❖ Tasks.
❖ Introduction.
❖ Tasks.
Ansible Playbooks & Projects
142
Shubham Londhe
Part IX: Ansible Playbooks & Projects (Day 58)
Introduction:
Introduction:
Ansible playbooks run multiple tasks, assign roles, and define configurations,
deployment steps, and variables. If you’re using multiple servers, Ansible
playbooks organize the steps between the assembled machines or servers
and get them organized and running in the way the users need them to.
Consider playbooks as the equivalent of instruction manuals.
Ansible playbooks are amazing, as you learned yesterday. What if you deploy
a simple web app using ansible, sounds like a good project, right?
Tasks/Exercises: 
❖ Write an ansible playbook to create a file on a different server.
❖ Write an ansible playbook to create a new user.
❖ Write an ansible playbook to install docker on a group of servers
Watch this video to learn about ansible Playbooks
❖ Write a blog about writing Ansible playbooks with the best practices.
Let me or anyone in the community know if you face any challenges
1. Task: 
2. Task: 


***

## Page 151

143
PART 10
Exploring Terraform
Hello Learners, you guys are doing every task by creating an
ec2 instance (mostly). Today let’s automate this process. How
to do it? Well, Terraform is the solution.


***

## Page 152

DAY 59
❖ What is Terraform?
❖ Tasks.
❖ Tasks.
Exploring Terraform
144
Shubham Londhe
Part X: Exploring Terraform (Day 59)
What is Terraform?
Terraform is an infrastructure as code (IaC) tool that allows you to create,
manage, and update infrastructure resources such as virtual machines,
networks, and storage in a repeatable, scalable, and automated way.
Tasks/Exercises: 
❖ Install Terraform on your system Refer to this link for installation.
❖ Why do we use terraform?
❖ What is Infrastructure as Code (IaC)?
❖ What is a Resource?
❖ What is a Provider?
❖ What is a State file in Terraform? What’s the importance of it?
❖ What is the Desired and Current State?
1. Task: 
2. Task answer below questions: 
❖ terraform init
❖ terraform init -upgrade
❖ terraform plan
❖ terraform apply
❖ terraform validate
❖ terraform fmt
❖ terraform destroy
Want a Free video Course for terraform? Click here.
3. Find purpose of basic Terraform commands: 


***

## Page 153

DAY 60
❖ Blocks and Resources in Terraform.
❖ Tasks.
❖ Provider Block.
❖ Resource.
❖ Tasks.
Terraform and Docker
145
Shubham Londhe
Part X: Terraform and Docker (Day 60)
Terraform needs to be told which provider to be used in the automation, hence we
need to give the provider name with source and version. For Docker, we can use
this block of code in your main.tf
Terraform block:
Tasks/Exercises: 
1. Create a Terraform script with Blocks and Resources: 
❖ kreuzwerker/docker, is shorthand for
registry.terraform.io/kreuzwerker/docker.
NOTE


***

## Page 154

146
Shubham Londhe
Part X: Terraform and Docker (Day 60)
Provider Block:
Resource:
The provider block configures the specified provider, in this case, docker. A
provider is a plugin that Terraform uses to create and manage your
resources.
Use resource blocks to define components of your infrastructure. A resource
might be a physical or virtual component such as a Docker container, or it
can be a logical resource such as a Heroku application.
Resource blocks have two strings before the block: the resource type and the
resource name. In this example, the first resource type is docker_image and
the name is Nginx.
Tasks/Exercises: 
1. Create a resource Block for an nginx docker image: 
❖ Install Terraform on your system Refer to this link for installation.
❖ Create a resource Block for running a docker container for nginx.
❖ In case Docker is not installed
sudo apt-get install docker.io sudo docker ps sudo
chown $USER /var/run/docker.sock
NOTE


***

## Page 155

147
Shubham Londhe
Part X: Terraform and Docker (Day 60)
RESOURCES
I can imagine, that Terraform can be tricky, so
best to use a Free video Course for terraform here.


***

## Page 156

DAY 61
❖ Introduction.
❖ Tasks.
❖ Data Types in Terraform.
❖ Tasks.
Terraform Variables
148
Shubham Londhe
Part X: Terraform Variables (Day 61)
variables in Terraform are quite important, as you need to hold values of names of
instance, configs, etc.
We can create variables.tf file which will hold all the variables.
MAP
These variables can be accessed by var object in main.tf
Introduction:
Data Types in Terraform:
Tasks/Exercises: 
1. Create a local file using Terraform Hint: 


***

## Page 157

149
Shubham Londhe
Part X: Terraform Variables (Day 61)
Tasks/Exercises: 
1. Task: 
❖ Use terraform to demonstrate usage of List, Set, and Object datatypes.
❖ Put proper screenshots of the outputs.
Use terraform refresh
To refresh the state by your configuration file, reloads the variables.


***

## Page 158

DAY 62
IAM (Identity Access Management) AWS Identity and Access Management
(IAM) is a web service that helps you securely control access to AWS
resources. You use IAM to control who is authenticated (signed in) and
authorized (has permissions) to use resources.
In order to connect your AWS account and Terraform, you need the access
keys and secret access keys exported to your machine.
❖ AWS CLI installed.
❖ AWS IAM user.
❖ Tasks.
Terraform with AWS
113
Shubham Londhe
Part X: Terraform with AWS (Day 62)
Provisioning on AWS is quite easy and straightforward with Terraform.
AWS CLI installed:
AWS IAM user:
Install required providers:
Install required providers:
The AWS Command Line Interface (AWS CLI) is a unified tool to manage your
AWS services. With just one tool to download and configure, you can control
multiple AWS services from the command line and automate them through
scripts.


***

## Page 159

150
Shubham Londhe
Part X: Terraform with AWS (Day 62)
Tasks/Exercises: 
1. Provision an AWS EC2 instance using Terraform: 
❖ Hint:


***

## Page 160

DAY 63
❖ Understanding Terraform Resources.
❖ Tasks.
Working with Terraform Resources
151
Shubham Londhe
Part X: Working with Terraform Resources (Day 63)
Understanding Terraform Resources:
A resource in Terraform represents a component of your infrastructure, such
as a physical server, a virtual machine, a DNS record, or an S3 bucket.
Resources have attributes that define their properties and behaviors, such as
the size and location of a virtual machine or the domain name of a DNS
record.
When you define a resource in Terraform, you specify the type of resource, a
unique name for the resource, and the attributes that define the resource.
Terraform uses the resource block to define resources in your Terraform
configuration.
Tasks/Exercises: 
1. Create a security group: 
❖ To allow traffic to the EC2 instance, you need to create a security group. Follow
these steps:
❖ In your main.tf file, add the following code to create a security group:
❖ Run Terraform init to initialize the Terraform project.
❖ Run Terraform apply to create the security group.


***

## Page 161

152
Shubham Londhe
Part X: Working with Terraform Resources (Day 63)
Tasks/Exercises: 
2. Create an EC2 instance: 
❖ Now you can create an EC2 instance with Terraform. Follow these steps:
❖ In your main.tf file, add the following code to create an EC2 Instance:
❖ Replace the ami and key_name values with your
own. You can find a list of available AMIs in the
AWS documentation.
❖ Run terraform apply to create the EC2 instance.
NOTE


***

## Page 162

DAY 64
❖ AWS S3 Bucket.
❖ Tasks.
Terraform and AWS S3 Bucket Creation and Management
153
Shubham Londhe
Part X: Terraform and AWS S3 Bucket Creation... (Day 64)
Tasks/Exercises: 
1. Create a security group: 
❖ Create an S3 bucket using Terraform.
❖ Configure the bucket to allow public read access.
❖ Create an S3 bucket policy that allows read-only access to a specific IAM user or
role.
❖ Enable versioning on the S3 bucket.
Amazon S3 (Simple Storage Service) is an object storage service that offers
industry-leading scalability, data availability, security, and performance. It can be
used for a variety of use cases, such as storing and retrieving data, hosting static
websites, and more.
In this task, you will learn how to create and manage S3 buckets in AWS.
RESOURCES
Terraform S3 bucket resource.


***

## Page 163

DAY 65
❖ Understanding Scaling.
❖ Tasks.
Scaling with Terraform
154
Shubham Londhe
Part X: Scaling with Terraform (Day 65)
Understanding Scaling:
Scaling is the process of adding or removing resources to match the
changing demands of your application. As your application grows, you will
need to add more resources to handle the increased load. And as the load
decreases, you can remove the extra resources to save costs.
Terraform makes it easy to scale your infrastructure by providing a
declarative way to define your resources. You can define the number of
resources you need and Terraform will automatically create or destroy the
resources as needed.
Tasks/Exercises: 
1. Create an Auto Scaling Group: 
❖ Auto Scaling Groups are used to automatically add or remove EC2 instances based on
the current demand. Follow these steps to create an Auto Scaling Group:
❖ In your main.tf file, add the following code to create an Auto Scaling Group:
❖ Run terraform apply to create the Auto Scaling Group.


***

## Page 164

155
Shubham Londhe
Part X: Scaling with Terraform (Day 65)
Tasks/Exercises: 
2. Test Scaling: 
❖ Go to the AWS Management Console and select the Auto Scaling Groups service.
❖ Select the Auto Scaling Group you just created and click on the "Edit" button.
❖ Increase the "Desired Capacity" to 3 and click on the "Save" button.
❖ Wait a few minutes for the new instances to be launched.
❖ Go to the EC2 Instances service and verify that the new instances have been
launched.
❖ Decrease the "Desired Capacity" to 1 and wait a few minutes for the extra
instances to be terminated.
❖ Go to the EC2 Instances service and verify that the extra instances have been
terminated.


***

## Page 165

DAY 66
❖ Introduction.
❖ Count.
❖ for_each.
❖ Tasks.
Meta-Arguments in Terraform
156
Shubham Londhe
Part X: Meta-Arguments in Terraform (Day 66)
Introduction:
When you define a resource block in Terraform, by default, this specifies one
resource that will be created. To manage several of the same resources, you
can use either count or for_each, which removes the need to write a
separate block of code for each one. Using these options reduces overhead
and makes your code neater.
Count is what is known as a ‘meta-argument’ defined by the Terraform
language. Meta-arguments help achieve certain requirements within the
resource block.
Next Page-


***

## Page 166

157
Shubham Londhe
Part X: Meta-Arguments in Terraform (Day 66)
Example
terraform {
required_providers {
aws = {
source = "hashicorp/aws"
version = "~> 4.16"
}
}
required_version = ">= 1.2.0"
}
provider "aws" {
region = "us-east-1"
}
resource "aws_instance" "server" {
count = 4
ami = "ami-08c40ec9ead489470"
instance_type = "t2.micro"
tags = {
Name = "Server ${count.index}"
}
}
Count:
The count meta-argument accepts a whole number and creates the number
of instances of the resource specified.
When each instance is created, it has its own distinct infrastructure object
associated with it, so each can be managed separately. When the
configuration is applied, each object can be created, destroyed, or updated
as appropriate.
eg.


***

## Page 167

158
Shubham Londhe
Part X: Meta-Arguments in Terraform (Day 66)
Example
Example
terraform {
required_providers {
aws = {
source = "hashicorp/aws"
version = "~> 4.16"
}
}
required_version = ">= 1.2.0"
}
provider "aws" {
region = "us-east-1"
}
locals {
ami_ids = toset([
"ami-0b0dcb5067f052a63",
"ami-08c40ec9ead489470",
])
}
resource "aws_instance" "server" {
for_each = local.ami_ids
ami = each.key
instance_type = "t2.micro"
tags = {
Name = "Server ${each.key}"
}
}
Multiple key value iteration
locals {
ami_ids = {
"linux" :"ami-0b0dcb5067f052a63",
"ubuntu": "ami-08c40ec9ead489470",
}
}
resource "aws_instance" "server" {
for_each = local.ami_ids
ami = each.value
instance_type = "t2.micro"
tags = {
Name = "Server ${each.key}"
}
}
for_each:
Like the count argument, the for_each meta-argument creates multiple
instances of a module or resource block. However, instead of specifying the
number of resources, the for_each meta-argument accepts a map or a set
of strings. This is useful when multiple resources are required that have
different values. Consider our Active Directory groups example, with each
group requiring a different owner.
Tasks/Exercises: 
Task: 
❖ Create the above Infrastructure as code and demonstrate the use of Count and
for_each.
❖ Write about meta-arguments and their use in Terraform.


***

## Page 168

DAY 67
❖ Introduction.
❖ Tasks.
Terraform Modules
159
Shubham Londhe
Part X: Terraform Modules (Day 67)
Introduction:
Below is the format on how to use modules:
Modules are containers for multiple resources that are used together. A
module consists of a collection of .tf and/or .tf.json files kept together in a
directory
A module can call other modules, which lets you include the child module's
resources into the configuration in a concise way.
Modules can also be called multiple times, either within the same
configuration or in separate configurations, allowing resource configurations
to be packaged and re-used.


***

## Page 169

160
Shubham Londhe
Part X: Terraform Modules (Day 67)
Tasks/Exercises: 
Explain the below in your own words and it shouldnt be copied
from Internet: 
❖ Write about different modules of Terraform.
❖ Difference between Root Module and Child Module.
❖ Are modules and Namespaces are same? Justify your answer for both Yes/No.


***

## Page 170

170
PART 11
Observability in DevOps 
Observability isn't just about monitoring; it's about gaining
deep insights into the behavior of systems through logs,
metrics, and traces. 


***

## Page 171

OBSERVABILITY IN DEVOPS 
In the modern landscape of cloud computing and microservices, the concept
of observability has become the cornerstone of operational excellence.
Observability isn't just about monitoring; it's about gaining deep insights into
the behavior of systems through logs, metrics, and traces. It empowers
DevOps teams to understand not only what is happening within their
infrastructure but also why it’s happening. 
Introduction to Observability: 
171
1. Definition: 
Observability is the measure of how well the internal states of a system can
be inferred from knowledge of its external outputs. It goes beyond
traditional monitoring to provide a comprehensive view of a system’s health
and performance. 
2. Key Components of Observability: 
Logs: Immutable records of discrete events that happened over time. 
Metrics: Numerical values that represent the aggregate data from multiple
events. 
Traces: The representation of a series of steps (or hops) that describe a
request's lifecycle within a distributed system. 
Events: Significant occurrences or changes in state within your environment. 
3. Other Considerations:
Context: The situational data that provides the backstory for events, metrics,
and traces. 
Correlation: The process of linking related pieces of information across logs,
metrics, and traces. 
What is Observability? 


***

## Page 172

1. Complexity of Modern Systems:
 - Systems are no longer monolithic; they’re composed of numerous
microservices, making fault detection and diagnosis increasingly complex.
 
2. Proactive Problem Solving:
 - High observability allows teams to detect and respond to issues before
they affect users. 
3. Performance Optimization:
 - Continuous observation helps in identifying and alleviating performance
bottlenecks. 
4. Business Intelligence:
 - Insights gathered can influence decision-making and strategy at the
business level. 
1. Logs: 
Importance: Logs provide the granularity needed to diagnose problems at a
specific point in time. 
Tools & Systems: Discussion of centralized logging solutions like ELK Stack
(Elasticsearch, Logstash, Kibana), Splunk, or Graylog. 
2. Metrics: 
Role: Metrics give a high-level overview of system health, which is crucial for
alerting and long-term trend analysis. 
Monitoring Solutions: Exploration of tools like Prometheus, Grafana, and
Amazon CloudWatch. 
3. Traces: 
Functionality: Traces are critical in distributed systems to track the flow of
requests and identify latency issues. 
Distributed Tracing Systems: Examination of solutions like Jaeger, Zipkin, and
AWS X-Ray. 
Why is Observability Necessary? 
Digging Deeper into Logs, Metrics, and Traces: 
172


***

## Page 173

Best Practices: How to effectively integrate observability into the CI/CD
pipeline. 
Alerting and On-Call Strategies: Crafting alerting rules that notify of
issues without causing alarm fatigue. 
Visualizing and Dashboarding: Techniques for visual data representation
for better understanding and quicker action. 
Incorporating Observability into DevOps: 
Remember, observability is a comprehensive
practice. It's not just about detecting when
things go wrong, but understanding why they go
wrong to make them right. It's a continuous,
iterative process that feeds into a culture of
continuous improvement. 
173


***

## Page 174

DAY 68
❖ Introduction to Prometheus.
❖ Why Prometheus? 
❖ Loki and Promtail: Streamlining Logs. 
Introduction to Prometheus and its Ecosystem 
Shubham Londhe
Part XI: Introduction to Prometheus and its Ecosystem  (Day 68)
Prometheus: The Backbone of Monitoring 
Metrics: The Pulse of Your Systems 
PromQL: Unleashing Querying Power 
Prometheus's Components Unpacked
Why Prometheus? 
Prometheus is the cornerstone of modern monitoring systems, known for its
time-series database, simplicity, and scalability. Today, we will understand its
components, how it integrates with your applications, and the significance of
metrics in observability. 
Metrics are vital signs of your system's health and performance. We'll delve
into how Prometheus collects, stores, and allows real-time analysis of these
metrics. 
The Prometheus Query Language (PromQL) is the heart of Prometheus's
querying capabilities. Learn the basics of PromQL to empower your
monitoring and alerting strategy. 
Service Discovery: Automatically detecting new service instances. 
Exporters: Fetching metrics from third-party systems.
Alerting Rules: Crafting rules to trigger notifications. 
AlertManager: Managing and routing alerts to your team. 
Adopting Prometheus is not just about monitoring; it's about creating a
responsive and resilient system that proactively manages the health of your
digital environment. 
174


***

## Page 175

Shubham Londhe
Part XI: Introduction to Prometheus and its Ecosystem (Day 68)
Grafana: The Window to Your Data 
Crafting Effective Dashboards 
Crafting Effective Dashboards 
Data Sources and Panels 
Alerting in Grafana 
Why Grafana? 
Loki and Promtail: Streamlining Logs
Grafana offers a compelling visualization suite, turning raw data into
informative dashboards. It's where data becomes insight, providing the
clarity needed for informed decision-making. 
We will guide you on setting up dashboards that provide actionable insights,
helping your team understand what's happening at a glance. 
We will guide you on setting up dashboards that provide actionable insights,
helping your team understand what's happening at a glance. 
Understanding how Grafana interfaces with various data sources, including
Prometheus, and how you can leverage different panel types to represent
your data effectively. 
Configure alerts within Grafana to stay proactive. Learn how to set up
notifications that keep you informed of potential issues before they escalate. 
We need Grafana for its unparalleled ability to make sense of vast data,
presenting it in a user-friendly format that fosters collaboration and action. 
Loki simplifies log aggregation, offering a cost-effective solution that
integrates seamlessly with the Grafana platform. 
Promtail: Understand how Promtail serves as the courier, bringing logs from varied
sources into Loki's centralized repository. 
From Loki to Grafana: Visualizing Logs 
We will trace the path from log collection to visualization and see how Grafana
brings logs to life, turning text into visual stories for quicker insights. 
175


***

## Page 176

DAY 68
❖ Introduction.
❖ Exploring Grafana's Universe.
❖ Tasks.
Mastering Resource Monitoring with Grafana 
Shubham Londhe
Part XI: Introduction to Prometheus and its Ecosystem (Day 68)
Introduction 
What is Grafana? 
Features of Grafana 
Why Grafana? 
Types of Monitoring with Grafana 
Congratulations on reaching this advanced stage of our journey! Your
dedication is truly commendable. As we've learned, active resource
monitoring is essential, but we can't always be on guard. That's where
intelligent tools like Grafana come into play. Today, we'll delve into
Grafana's capabilities to understand how it can transform your monitoring
routine. 
Grafana is a multi-platform open-source analytics and interactive
visualization web application. It provides charts, graphs, and alerts for the
web when connected to supported data sources. 
Explore the rich features Grafana offers, such as a variety of graphs and
dashboards, alert rules, multi-tenant support, and integration with numerous
databases and data sources. 
Understand the rationale behind choosing Grafana for your monitoring
needs — its ability to provide a comprehensive overview of your operational
metrics, customizable alerts, and user-friendly dashboards. 
Identify the types of monitoring you can perform with Grafana, from
infrastructure monitoring to application performance monitoring, and how it
can be tailored to various operational needs. 
176


***

## Page 177

Shubham Londhe
Part XI: Introduction to Prometheus and its Ecosystem (Day 68)
Databases Compatible with Grafana 
Metrics and Visualizations in Grafana 
Grafana vs Prometheus 
Dive into the list of databases that Grafana can connect with, such as
Prometheus, InfluxDB, Elasticsearch, MySQL, and more, and the unique
advantages each integration offers. 
Get hands-on with metrics in Grafana — how they are collected, stored, and
visualized. Create your first dashboard panel to see these metrics in action. 
Discuss the distinct roles Grafana and Prometheus play in the monitoring
ecosystem, their interplay, and how they complement each other. 
Tasks/Exercises: 
1. Create a Dashboard: 
2. Alert Configuration: 
3. Data Source Integration: 
4. Compare and Contrast: 
❖ Assemble a dashboard in Grafana that includes different panel types. Aim to
visualize CPU usage, memory consumption, and network IO from a Prometheus data
source. 
❖ Set up alerting rules in Grafana for the dashboard you've created. Ensure
you receive notifications for critical thresholds like high CPU or memory
usage. 
❖ Connect a new data source to your Grafana instance. If you're feeling
adventurous, choose one you're not familiar with and explore its integration
capabilities. 
❖ Write a short comparison between Grafana and Prometheus focusing on their
monitoring strengths and when you would choose one over the other. 
177


***

## Page 178

Shubham Londhe
Part XI: Introduction to Prometheus and its Ecosystem (Day 68)
❖ After completing these tasks, reflect on the
learning curve of Grafana and how it can be a game-
changer in monitoring solutions. Think about the
scenarios where Grafana’s visualization capabilities
could be leveraged to provide insights that raw data
from Prometheus might not readily reveal. 
NOTE
178


***

## Page 179

DAY 69
❖ Introduction.
❖ Tasks.
Setting Up Grafana on AWS EC2 
Shubham Londhe
Part XI: Setting Up Grafana on AWS EC2 (Day 69)
Introduction 
Good day, enthusiasts! Your understanding of Grafana's theoretical aspects
should now be solid. It's time to roll up our sleeves and dive into the practical
application of what you've learned. 
Today's focus will be setting up Grafana on an AWS EC2 instance. This
exercise will give you hands-on experience in deploying Grafana in a cloud
environment, a common scenario in real-world applications. 
Tasks/Exercises: 
1. Launch an EC2 Instance: 
❖ Begin by launching a new EC2 instance on AWS. 
❖ Choose an AMI (Amazon Machine Image), like Ubuntu Server, which is
compatible with Grafana. 
❖ Select an instance type suitable for your Grafana needs. A t2.micro can
suffice for a start. 
❖ Configure instance details, storage, and security groups appropriately.
Ensure that you allow HTTP and HTTPS traffic, as well as the specific port
Grafana uses (default is 3000) in your security group settings. 
179


***

## Page 180

Shubham Londhe
Part XI: Setting Up Grafana on AWS EC2 (Day 69)
Tasks/Exercises: 
2. Install Grafana: 
3. Access Grafana: 
4. Secure Your Grafana Instance: 
❖ Once your EC2 instance is running, connect to it using SSH. 
❖ Update your package manager and install Grafana using the official
documentation as a guide. Here is a quick rundown: 
❖ Add Grafana's repository to your package manager's sources list. 
❖ Add the GPG key to ensure the integrity of the software. 
❖ Install Grafana with your package manager. 
❖ Start the Grafana server and ensure that it's set to launch on boot. 
❖ With Grafana installed and running, you can access it by typing the EC2
instance's public IP address followed by the port number (e.g., http://your-
ec2-ip:3000) into a web browser. 
❖ You will be greeted with the Grafana login page (default credentials are
admin for both username and password, which you'll be prompted to change). 
❖ Change the default password as prompted. 
❖ Consider setting up an SSL/TLS certificate for your Grafana dashboard to
ensure encrypted connections. Let's Encrypt is a good option for a free
certificate. 
❖ For extra security, set up a reverse proxy with Nginx or Apache to manage
SSL termination and to avoid exposing Grafana directly to the internet. 
❖ This task will deepen your understanding of how
to deploy a monitoring solution in a cloud
environment. It's an essential skill for DevOps
professionals and anyone involved in managing cloud
infrastructure. 
NOTE
180


***

## Page 181

Shubham Londhe
Part XI: Setting Up Grafana on AWS EC2 (Day 69)
RESOURCES
❖ For a step-by-step guide, you can refer to Chetan
Rakhra’s LinkedIn Post and the official Grafana
documentation. 
181


***

## Page 182

DAY 70
❖ Introduction.
❖ Tasks.
Connecting EC2 Instances with Grafana for Monitoring 
Shubham Londhe
Part XI: Connecting EC2 Instances with Grafana... (Day 70)
Introduction 
Bravo on setting up Grafana! Your setup is the foundation for stepping into
the realm of active monitoring. 
Today, you’ll harness the power of Grafana to monitor resources across
different environments. You will be connecting Grafana to both a Linux and
a Windows EC2 instance to observe various server components. 
Tasks/Exercises:Cross-Platform Monitoring with
Grafana 
1. Prepare Your EC2 Instances: 
2. Set Up Data Source in Grafana: 
3. Create Dashboards for Monitoring: 
❖ Ensure you have both Linux and Windows EC2 instances running. 
❖ Install and configure the CloudWatch agent on both EC2 instances to collect
metrics and logs. AWS provides detailed instructions on how to do this for both
Linux and Windows.  
❖ In your Grafana dashboard, add AWS CloudWatch as a data source. 
❖ Provide the necessary credentials and details. You can use an IAM role or
access keys that have permission to access CloudWatch metrics and logs. 
❖ Now, create separate dashboards for your Linux and Windows instances. 
❖ Choose relevant metrics for each type of server, such as CPU utilization,
memory usage, disk I/O, and network stats. 
❖ Configure the dashboards to pull the data from your CloudWatch data source,
applying filters to differentiate between the Linux and Windows instance
metrics. 
182


***

## Page 183

Shubham Londhe
Part XI: Connecting EC2 Instances with Grafana... (Day 70)
Tasks/Exercises: 
4. Set Up Alerts (Optional): 
❖ If you wish, set up alerts for specific thresholds on your metrics. For
example, you might want to be notified if CPU usage exceeds 80% for more than 5
minutes. 
❖ Configure Grafana to send alerts to your preferred notification channel,
such as email or Slack. 
183


***

## Page 184

DAY 71
❖ Introduction.
❖ Enhancing Your Monitoring Capabilities with Grafana.
❖ Today's Challenges. 
Advanced Grafana Integrations and Dashboard Customizations 
Shubham Londhe
Part XI: Advanced Grafana Integrations and Dashboard... (Day 71)
Introduction 
Enhancing Your Monitoring Capabilities with Grafana 
Superb work on connecting your EC2 instances to Grafana! Today, you'll
expand Grafana's functionality by exploring advanced integrations and
dashboard customizations. 
1. Explore Additional Data Sources: 
Investigate other data sources that Grafana supports. Consider adding metrics
from systems like SQL databases, web analytics, or even IoT devices. 
Experiment by adding at least one new data source to Grafana that can offer
insights different from what AWS CloudWatch provides. 
2. Incorporate Plugins:
 Grafana's plugin ecosystem allows you to extend its capabilities. Browse through
the Grafana 
plugins page and select one that could benefit your monitoring setup.
 Install and configure the plugin. This could be a new panel type, data source, or
an app that 
provides additional features.
3. Customize Dashboards: 
Refine your dashboards with more advanced visualizations. For example, you
might use heatmaps to show variations in server load over time or geolocation
panels to display global traffic sources. 
Use Grafana's templating and variable features to make your dashboards more
interactive and dynamic. This allows for quick adjustments to what data you're
viewing, such as switching between different EC2 instances or time ranges. 
184


***

## Page 185

Shubham Londhe
Part XI: Advanced Grafana Integrations and Dashboard... (Day 71)
4. Annotations and Logs: 
Dive into Grafana’s annotations feature to mark events on your graphs.
Annotations can be useful for correlating metrics changes with deployments,
outages, or other significant events. 
If you haven’t already, configure Grafana to display logs. This could be
CloudWatch logs or integrating with a log aggregation tool such as Loki, allowing
you to see logs and metrics side by side. 
Tasks/Exercises: 
1. Task 1
2. Task 2
❖ Can you create a dashboard that shows both real-time and historical data
with annotations marking important events? 
❖ Share a custom visualization you've created that uniquely represents the
data from your new data source. 
❖ Don't keep your achievements to yourself. Take a
snapshot of your most creative dashboard and share
it on LinkedIn. 
NOTE
185


***

## Page 186

DAY 72
❖ Introduction.
❖ Deep Dive into Container Metrics.
❖ Today's Task’s. 
Integrating Docker Container Monitoring with Grafana 
Shubham Londhe
Part XI: Integrating Docker Container Monitoring with Grafana (Day 72)
Introduction 
Deep Dive into Container Metrics 
Great progress! As you're getting more comfortable with Grafana, it's time
to dive deeper into container monitoring. Today, we'll focus on Docker, an
essential tool for developers and DevOps professionals alike. 
1. Understanding Docker Metrics: 
Before we can monitor, we need to understand what Docker metrics are
available and why they are essential. Metrics like container CPU usage, memory
usage, network I/O, and block I/O are crucial indicators of container
performance and health. 
2. Setting Up Docker Metrics Collection: 
Docker engine exposes metrics in the Prometheus format natively or via third-
party tools like cAdvisor. Ensure that your Docker engine or any additional tooling
required for metrics collection is correctly configured to expose these metrics. 
3. Installing and Configuring the Docker Grafana Plugin: 
Grafana has plugins specifically designed for Docker monitoring. Install the
Docker Grafana plugin and configure it to connect to your Docker metrics
endpoint. 
Tasks/Exercises: 
1. Task 1
❖ Prepare your Docker environment on EC2 using User Data scripts to automate
the process. This ensures that any EC2 instance you launch comes pre-configured
for Docker. 
186


***

## Page 187

Shubham Londhe
Part XI: Integrating Docker Container Monitoring with Grafana (Day 72)
Tasks/Exercises: 
2. Task 2
3. Task 3
4. Task 4
❖ Deploy at least two Docker containers running simple applications (like a
to-do list app). Make sure these containers are properly instrumented to send
metrics. 
❖ Integrate Docker metrics into Grafana. You'll need to enable the Docker
plugin in Grafana and configure it to receive data from your Docker containers. 
❖ Visualize Docker metrics in Grafana. Create a new dashboard in Grafana
dedicated to your Docker containers. Add panels to display real-time logs and
key performance metrics for each container. 
If you’re up for a bonus challenge, take the
integration one step further: 
❖ Integrate Prometheus with Grafana and set it up
to monitor your Docker containers. Use the Bonus
reference video as a starting point, but try to
explore and set it up on your own. 
BONUS CHALLENGE
RESOURCES
❖ Monitoring #Docker Using #Grafana | Monitor Docker
Containers with Grafana 
❖ Monitoring Docker using Prometheus and grafana
187


***

## Page 188

DAY 73
❖ Introduction.
❖ Understanding the Power of Dashboards.
❖ Today's Task’s. 
Building and Refining Grafana Dashboards 
Shubham Londhe
Part XI: Building and Refining Grafana Dashboards (Day 73)
Introduction 
Understanding the Power of Dashboards 
Mastering Grafana dashboards is crucial for effective monitoring. Today,
we'll put together what you've learned so far by building a comprehensive
dashboard that visualizes a variety of metrics. 
1. What Makes a Good Dashboard:
A well-designed dashboard provides a clear overview of the metrics that matter
most. It’s not just about displaying data—it’s about presenting it in a way that’s
both insightful and actionable. 
2. Panel Configuration: 
Each panel on a dashboard can be tailored to show data in different formats,
such as graphs, gauges, tables, or custom visualizations. Remember, the goal is
to make the data understandable at a glance. 
3. Query Efficiency: 
The queries should be as efficient as possible to not overburden the data source,
especially when dealing with time-series data or when operating at scale. 
Tasks/Exercises: 
1. Task 1
❖ Start by creating a new Grafana dashboard. Explore the different types of
panels available and think about what story you want each panel to tell. 
188


***

## Page 189

Shubham Londhe
Part XI: Building and Refining Grafana Dashboards (Day 73)
Tasks/Exercises: 
2. Task 2
3. Task 3
4. Task 4
5. Task 5
❖ Add a panel to the dashboard. Use the provided PromQL query to show the rate
of requests over the last five minutes, grouped by route. Remember to use the
shift and enter keys to execute the query. 
❖ Modify the legend to make it more informative. You're already provided with
a template for renaming time series in the legend—apply this to your panel. 
❖ Customize your panel's appearance and settings, such as the title. Aim for
clarity and ease of understanding. 
❖ Save your dashboard. Give it a descriptive name that reflects its purpose
and the insights it provides. 
❖ Now that you have a basic dashboard, start
thinking about more complex configurations. What
other metrics would be valuable? How can you arrange
panels for maximum insight? 
NOTE
189


***

## Page 190

DAY 74
❖ Introduction.
❖ Today's Task’s. 
❖ Document Your Progress. 
Mastering Grafana Alerting 
Shubham Londhe
Part XI: Mastering Grafana Alerting (Day 74)
Introduction 
Introduction to Grafana Alerting: 
Welcome to the next step in your journey with Grafana. Today, we focus on a
critical aspect of monitoring: Alerting. Being proactive rather than reactive
to issues in your environment is key to maintaining reliability and
performance. 
1. Importance of Alerting: 
Alerts are the backbone of a monitoring system, allowing teams to detect and
respond to issues in real-time. A robust alerting system can dramatically decrease
downtime and improve system reliability. 
2. Capabilities of Grafana Alerting: 
Grafana's alerting features let you create and manage alerts across the entire
stack. With support for various data sources and rich customization options,
Grafana can notify you through different channels like email, Slack, PagerDuty,
and more. 
3. Alert Rules and Conditions: 
Understanding how to set conditions and thresholds that trigger alerts is crucial.
Grafana allows you to define complex conditions based on your metrics data. 
Tasks/Exercises: 
1. Task 1
❖ Set up Grafana Cloud if you haven't already. It's a managed service that
saves you from the overhead of maintaining Grafana, alerting, metrics, and
logging infrastructure. 
190


***

## Page 191

Shubham Londhe
Part XI: Mastering Grafana Alerting (Day 74)
Tasks/Exercises: 
2. Task 2
3. Task 3
❖ Implement sample alerting in Grafana. Start by setting up a basic alert
based on a threshold of a metric you're already collecting in your dashboard. 
❖ Review the suggested blog or other documentation on Grafana's website to
understand the alerting workflow within Grafana, including alert rules,
conditions, and notification channels. 
❖ Share your experience with setting up alerts in
Grafana Cloud. Write about the process, any
challenges you faced, and how you resolved them.
 
❖ Use the hashtag #GrafanaAlertingDay when you post
about today's task on LinkedIn or any other
professional network. Your journey could be
insightful and encouraging to others. 
DOCUMENT YOUR PROGRESS
191


***

## Page 192

DAY 75
❖ Introduction.
❖ Understanding AWS Alerts.
❖ Tasks for Today. 
❖ Share Your Insights. 
Alert Configuration for AWS Resources in Grafana Cloud 
192
Shubham Londhe
Part XI: Alert Configuration for AWS Resources in Grafana... (Day 75)
Introduction: 
Understanding AWS Alerts: 
Alerting is a fundamental element of any monitoring strategy. It ensures that
you're promptly informed about potential issues or deviations in your
environment. Today, you'll set up alerts for two crucial areas in AWS: EC2
instances and AWS Billing. 
1. EC2 Instance Monitoring: 
Setting up alerts for EC2 can help you monitor CPU utilization, disk activity,
network usage, and instance status checks. Timely alerts can help you scale,
troubleshoot, or even automate responses to changes in your EC2 instances. 
2. AWS Billing Alerts: 
Cost management is an essential part of cloud management. Billing alerts can
help you avoid surprises on your AWS bill by notifying you when your usage costs
exceed certain thresholds. 
Tasks/Exercises: 
1. Task 1
2. Task 2
❖ Create alerts for your EC2 instance. You may want to monitor for high CPU
usage, memory consumption, or disk I/O spikes. Grafana Cloud allows you to set
up sophisticated alerts based on metrics collected from AWS CloudWatch. 
❖ Set up billing alerts in Grafana Cloud. While AWS provides native billing
alerts, integrating this with Grafana can centralize your monitoring and
alerting strategy. Keep an eye on unexpected spikes in your AWS billing
dashboard. 


***

## Page 193

Shubham Londhe
Part XI: Alert Configuration for AWS Resources in Grafana... (Day 75)
❖ Document the process of setting up both EC2 and
AWS Billing alerts. Discuss any challenges you
encountered and how the alerts could prevent
potential issues. 
SHARE YOUR INSIGHTS
RESOURCES
❖ Use the provided LinkedIn reference post for
insights and guidance on how to approach this task.
 
❖ Explore the AWS CloudWatch data source plugin for
Grafana for detailed instructions on integrating AWS
metrics into Grafana. 
193


***

## Page 194

DAY 76
❖ Introduction.
❖ Understanding Prometheus.
❖ Today's Learning Goals. 
❖ Tasks for Today. 
Diving Deeper into Prometheus 
Shubham Londhe
Part XI: Diving Deeper into Prometheus (Day 76)
Introduction: 
Understanding Prometheus: 
Understanding Prometheus: 
Today's Learning Goals: 
You've seen Prometheus in action as it integrates with Grafana. Today, you'll
dive deeper into Prometheus and understand how it stands at the core of
service monitoring and alerting. 
Prometheus is a powerhouse in the world of open-source monitoring and
alerting toolkit systems. Its architecture is designed to handle time-series
data with high efficiency and reliability. 
Prometheus is a powerhouse in the world of open-source monitoring and
alerting toolkit systems. Its architecture is designed to handle time-series
data with high efficiency and reliability. 
1. Architecture:
 - Comprehend how Prometheus's architecture allows it to gather, store, process,
and alert on metrics. 
2. Features: 
- Study the features that make Prometheus a popular choice, such as its powerful
data model, query language, and integration capabilities. 
3. Components:
 - Understand the various components such as the Prometheus server,
Alertmanager, 
exporters, Pushgateway, etc., and how they interact with each other.
194


***

## Page 195

Shubham Londhe
Part XI: Diving Deeper into Prometheus (Day 76)
4. Data Storage:
 - Learn about the database Prometheus uses to store its data and how it’s
optimized for time-series data.
5. Data Retention:
 - Discover the default retention period for data in Prometheus and how this can be
configured according to the needs of a project. 
Tasks/Exercises: 
1. Task 1
2. Task 2
3. Task 3
4. Task 4
5. Task 5
❖ Create a mind map or a detailed note on the architecture of Prometheus. How
does the data flow within the system? Where are the potential bottlenecks, and
how does Prometheus ensure high availability and reliability? 
❖ List down the key features of Prometheus that differentiate it from other
monitoring tools. What are the unique benefits it offers, especially concerning
time-series data? 
❖ Explore each component of Prometheus. You could even draw a diagram showing
how they interact with each other.  
❖ Research the time-series database that Prometheus uses. How does it work
under the hood to store vast amounts of metric data efficiently? 
❖ Find out the default data retention configuration in Prometheus. How can one
change this, and what are the implications of storing more data or pruning data
more aggressively? 
195


***

## Page 196

Shubham Londhe
Part XI: Diving Deeper into Prometheus (Day 76)
RESOURCES
❖ The provided DevOpsSchool blog post is a great
resource for interview preparation and will reinforce
your understanding of Prometheus.
196


***

## Page 197

197
PART 12
Starting the journey of
projects...


***

## Page 198

DAY 77
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
❖ Validation of Task Completion.
Project 1: CI/CD Pipeline Automation with Jenkins and
GitHub 
Shubham Londhe
Part XII: Project 1: CI/CD Pipeline Automation with Jenkins... (Day 77)
Project Overview:
Project Objective: 
Skills to be Showcased: 
In today's world, Continuous Integration and Continuous
Delivery/Deployment (CI/CD) are vital practices in software development,
enhancing code quality and enabling rapid deployment. Your goal is to
create a seamless process that automates the stages of building, testing,
and deployment through Jenkins, orchestrated with GitHub as your source
control system. 
Set up a Jenkins pipeline that automates the build, test, and deployment
phases of your web application. 
Ensure the pipeline is triggered via a GitHub webhook whenever code is
pushed to the repository. 
Implement stages in your Jenkinsfile for clean builds, testing phases, and
deployment strategies. 
Configure notifications for build and deployment statuses. 
DevOps practices 
Jenkins for automation 
GitHub for version control and as a CI trigger 
Writing Jenkinsfiles (Pipeline as Code) 
Implementing webhooks 
Automation testing frameworks (if applicable) 
198


***

## Page 199

Shubham Londhe
Part XII: Project 1: CI/CD Pipeline Automation with Jenkins... (Day 77)
Tasks/Exercises: 
1. Task 1
Subtask 1 
Subtask 2
Subtask 3
❖ Set up the basic environment needed for your CI/CD pipeline. 
❖ Install and configure Jenkins on your local machine or a VM. 
❖ Create a new repository on GitHub for your web application code. 
❖ Write a basic 'Hello World' web application or use an existing project. 
Subtask 4
❖ Initialize your GitHub repository with the web application code. 
Subtask 5
❖ Add a Jenkinsfile to your repository with placeholder stages for 'Build',
'Test', and 'Deploy'. 
Subtask 6
❖ Configure a webhook in GitHub to trigger your Jenkins pipeline on push
events. 
Deliverables: 
A GitHub repository with your web application code and a Jenkinsfile. 
Screenshots or a video showing the setup process and the configured webhook
in GitHub. 
A brief documentation on how you set up Jenkins and the rationale behind the
configurations you chose. 
199


***

## Page 200

Shubham Londhe
Part XII: Project 1: CI/CD Pipeline Automation with Jenkins... (Day 77)
ADDITIONAL RESOURCES
❖ Look for tutorials on setting up Jenkins if you're
unfamiliar with the process. 
❖ Research GitHub webhook integration with Jenkins
for automatic triggering of builds. 
❖ Explore Jenkins documentation to understand the
pipeline syntax and the various directives used
within a Jenkinsfile.  
Validation of Task Completion: 
Push a change to your GitHub repository and demonstrate that it triggers a new
build in Jenkins. 
Ensure your Jenkins dashboard shows the pipeline stages as defined in your
Jenkinsfile. 
200


***

## Page 201

DAY 78
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
❖ Validation of Task Completion.
Project 2: Automated Deployment Pipeline with Jenkins
Declarative Syntax 
Shubham Londhe
Part XII: Project 2: Automated Deployment Pipeline... (Day 78)
Project Overview:
Project Objective: 
Skills to be Showcased: 
For this project, you will focus on mastering Jenkins' declarative pipeline
syntax to automate your web application's deployment process. The pipeline
you construct will be robust, including multiple stages that take your code
from source control to a fully deployed state in both staging and production
environments. You will also integrate acceptance testing to ensure that only
code that meets your quality standards is deployed to production. 
Utilize Jenkins' declarative pipeline syntax to create a multi-stage pipeline. 
Build confidence in your deployment process by integrating testing stages that
must pass before deployment to production. 
Gain familiarity with environment handling within Jenkins pipelines. 
Implement conditional stages for deployment based on test results. 
DevOps & CI/CD concepts 
Jenkins Pipeline as Code 
Declarative syntax in Jenkinsfile 
Automated testing integration 
Deployment strategies 
201


***

## Page 202

Shubham Londhe
Part XII: Project 2: Automated Deployment Pipeline... (Day 78)
❖ Define the pipeline stages (Build, Test, Deploy to Staging, Acceptance
Tests, Deploy to Production) in your Jenkinsfile.
Tasks/Exercises: 
Task 1: Set up your Jenkins pipeline using the declarative
syntax for your web application. 
Subtask 1 
Subtask 2
Subtask 3
Subtask 4
❖ Familiarize yourself with Jenkins' declarative pipeline syntax.
❖ Configure your Jenkins environment with necessary plugins and tools for
building and testing your application.
❖ Set up two separate deployment environments, one for staging and one for
production.
Deliverables: 
A Jenkinsfile containing the declarative pipeline code. 
Documentation of the pipeline flow, detailing what happens at each stage. 
Evidence of a simulated deployment process showing the pipeline executing
successfully through all stages. 
A mechanism within the pipeline for reviewing and handling test results. 
Subtask 5
❖ Implement acceptance tests within your pipeline that must pass for the
production deployment to proceed.
Subtask 6
❖ Ensure that the deployment to production is conditional on the acceptance
tests passing. 
202


***

## Page 203

Shubham Londhe
Part XII: Project 2: Automated Deployment Pipeline... (Day 78)
ADDITIONAL RESOURCES
RESOURCES
❖ Declarative Pipeline syntax documentation on the
Jenkins website.
❖ Guides on setting up staging and production
environments that are accessible by Jenkins. 
❖ Examples of acceptance tests that can be automated
within a Jenkins pipeline.  
❖ Project-2-devops-implementation 
Validation of Task Completion: 
Run a test build with an intentional error in the code to ensure the pipeline halts
at the testing stage. 
Correct the error, rerun the pipeline, and validate that it completes the staging
and acceptance test stages, culminating in a production deployment. 
203


***

## Page 204

DAY 79
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
❖ Validation of Task Completion.
Project 3: Hosting a Static Website on AWS S3 
Shubham Londhe
Part XII: Project 3: Hosting a Static Website on AWS S3 (Day 79)
Project Overview:
Project Objective: 
Skills to be Showcased: 
You are tasked with deploying a static website using Amazon Web Services'
Simple Storage Service (S3). AWS S3 offers reliable, scalable, and
inexpensive object storage. By utilizing S3, you'll demonstrate how to set up
a website without the need for a server, emphasizing the use of cloud
resources for hosting scalable and cost-effective web solutions. 
Learn to configure AWS S3 buckets for static website hosting. 
Understand and apply the necessary permissions and policies for public
access. 
Implement best practices for hosting static assets on S3. 
Attach a custom domain name to the S3 bucket and ensure proper DNS
configuration. 
Cloud Services (AWS S3) 
DNS and Domain Configuration 
Cloud Security and IAM 
Static Website Deployment 
204


***

## Page 205

Shubham Londhe
Part XII: Project 3: Hosting a Static Website on AWS S3 (Day 79)
❖ Create an AWS S3 bucket and configure it for static website hosting. 
Tasks/Exercises: 
Task 1: Host your static website using an AWS S3 bucket. 
Subtask 1 
Subtask 2
Subtask 3
Subtask 4
❖ Register or choose a domain name for your website. 
❖ Set up the correct bucket policy to allow public read access to the website.
❖  Upload your website files to the S3 bucket. 
Deliverables: 
A live URL of your static website hosted on AWS S3. 
Screenshots or documentation detailing the S3 bucket configuration. 
A summary of the steps taken to secure and provide public access to the
website. 
Evidence of domain name configuration pointing to the hosted website. 
Subtask 5
❖ Configure a Content Delivery Network (CDN) using AWS CloudFront to
distribute your website (optional for performance optimization). 
Subtask 6
❖ Update the DNS records to point your domain to the S3 bucket or CloudFront
distribution. 
205


***

## Page 206

Shubham Londhe
Part XII: Project 3: Hosting a Static Website on AWS S3 (Day 79)
ADDITIONAL RESOURCES
RESOURCES
❖ AWS documentation on hosting a static website on
S3.
❖ Guides on setting up DNS records with popular
domain registrars for AWS S3 static hosting. 
❖ Best practices for security and scalability when
hosting websites on AWS.   
❖ Project 3 — DevOps (Implementation) - Chetan Rakhra
- Medium 
Validation of Task Completion: 
Run a test build with an intentional error in the code to ensure the pipeline halts
at the testing stage. 
Correct the error, rerun the pipeline, and validate that it completes the staging
and acceptance test stages, culminating in a production deployment. 
206


***

## Page 207

DAY 80
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
❖ Validation of Task Completion.
Project 4: Web Application Deployment with Docker Swarm 
Shubham Londhe
Part XII: Project 4: Web Application Deployment... (Day 80)
Project Overview:
Project Objective: 
Skills to be Showcased: 
Deploying a web application with high availability and scalability is crucial
for modern software solutions. Docker Swarm provides the tools necessary to
create, deploy, and manage a cluster of Docker engines. Your project aims
to utilize Docker Swarm to orchestrate containers for a web application,
demonstrating its robust features like load balancing, rolling updates, and
self-healing deployments. 
Gain hands-on experience with container orchestration using Docker Swarm. 
Understand the process of packaging applications into containers using
Dockerfile. 
Learn to configure and manage a Swarm cluster to ensure high application
availability. 
Implement rolling updates for zero-downtime deployments. 
Docker and Docker Swarm 
Container Orchestration 
Microservices Deployment 
CI/CD Integration 
Load Balancing and Networking 
207


***

## Page 208

Shubham Londhe
Part XII: Project 4: Web Application Deployment... (Day 80)
❖ Deploy your containerized application as a service in the Swarm with
replicas for high availability.
❖ Initialize a Docker Swarm mode on a cluster of machines.
Tasks/Exercises: 
Task 1: Deploy a web application using Docker Swarm.  
Subtask 1 
Subtask 2
Subtask 3
Subtask 4
❖ Write a Dockerfile to containerize your web application. 
❖  Configure rolling updates for your application service to ensure zero
downtime during deployments.
Deliverables: 
The Dockerfile is used to package the web application.
Documentation or scripts that detail the Swarm initialization and service
deployment process. 
Evidence of a successful rolling update deployment.
Screenshots or logs showing load balancing and failover handling in action. 
Subtask 5
❖ Set up load balancing to distribute traffic evenly among the container
instances.
Subtask 6
❖ Test service discovery and failover by intentionally shutting down
instances to observe automatic recovery. 
208


***

## Page 209

Shubham Londhe
Part XII: Project 4: Web Application Deployment... (Day 80)
ADDITIONAL RESOURCES
RESOURCES
❖ Official Docker documentation for Docker Swarm. 
❖ Tutorials on writing Dockerfiles for web
applications. 
❖ Articles on best practices for high availability
with Docker Swarm. 
❖ Project 3 — DevOps (Implementation) - Chetan Rakhra
- Medium 
Validation of Task Completion: 
Access the web application through a browser to confirm it is live and
responsive. 
Verify the rolling update process by updating the application and ensuring
there is no downtime. 
Test the load balancing by observing the distribution of requests across the
container instances. 
209


***

## Page 210

DAY 81
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
Project 5: Deploying a Netflix Clone on Kubernetes 
Shubham Londhe
Part XII: Project 5: Deploying a Netflix Clone on Kubernetes (Day 81)
Project Overview:
Project Objective: 
Skills to be Showcased: 
Kubernetes has emerged as a de facto standard for orchestrating
containerized applications. This project entails deploying a Netflix clone, a
complex web application, on a Kubernetes cluster. You will create Docker
images, utilize Kubernetes manifests to define your application's
infrastructure, and manage the deployed services with Kubernetes tools for
monitoring and scalability. 
Learn how to deploy and manage applications on Kubernetes. 
Understand the creation of Docker images and Kubernetes manifests. 
Implement high availability, scaling, and self-healing features provided by
Kubernetes. 
Gain practical skills with Kubernetes Dashboard and kubectl for application
management. 
Kubernetes Deployment and Management 
Docker Containerization 
Application Scaling and Load Balancing 
Infrastructure as Code (IaC) with Kubernetes Manifests 
Application Monitoring 
210


***

## Page 211

Shubham Londhe
Part XII: Project 5: Deploying a Netflix Clone on Kubernetes (Day 81)
Task 1: Deploy a Netflix clone application on a Kubernetes
cluster.   
❖ Write Kubernetes manifests for the required Deployment, Service, and
other resources. 
❖ Create Docker images for the Netflix clone and its dependencies.
Tasks/Exercises: 
Subtask 1 
Subtask 2
Subtask 3
Subtask 4
❖ Locate a suitable Netflix clone code repository on GitHub. 
❖ Deploy the Netflix clone onto your Kubernetes cluster using the kubectl
command-line tool.
Deliverables: 
The GitHub repository link for the Netflix clone source code. 
Dockerfiles for creating the required Docker images. 
Kubernetes manifests files used to deploy the application. 
Evidence of a successfully deployed application accessible via a web browser. 
Screenshots of the Kubernetes Dashboard showing the deployed resources. 
Subtask 5
❖ Ensure the application is properly exposed to the internet using
Kubernetes Services or Ingress. 
Subtask 6
❖ Use Kubernetes Dashboard to visualize the deployed application's
architecture and status. 
211


***

## Page 212

DAY 82
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
Project 6: Deploying a Node.js App on AWS ECS Fargate and
AWS ECR 
Shubham Londhe
Part XII: Project 6: Deploying a Node.js App on AWS ECS...(Day 82)
Project Overview:
Project Objective: 
Skills to be Showcased: 
AWS ECS Fargate allows you to run containers without having to manage
servers or clusters. AWS ECR is a Docker container registry that simplifies
storing, managing, and deploying Docker container images. This project will
take you through the process of deploying a Node.js application using these
services, showcasing the ease of deploying containerized applications in the
cloud. 
Gain hands-on experience with AWS ECS Fargate and AWS ECR. 
Understand the workflow of containerized deployment on AWS. 
Explore the benefits of serverless computing with Fargate. 
Learn to build, tag, and push Docker images to AWS ECR. 
Set up a continuous delivery pipeline for a Node.js application. 
AWS ECS Fargate Service Deployment 
AWS ECR Image Management 
Docker Operations 
AWS CLI Proficiency 
Infrastructure as Code (IaC) Practices 
212


***

## Page 213

Shubham Londhe
Part XII: Project 6: Deploying a Node.js App on AWS ECS...(Day 82)
Task 1: Deploy a Node.js application on AWS ECS Fargate using
an image stored in AWS ECR.  
❖ Set up the AWS CLI on your local machine and authenticate with your AWS
account. 
❖ Build a Docker image from the Dockerfile within the cloned repo.
Tasks/Exercises: 
Subtask 1 
❖ Find and clone a Node.js application repository from GitHub with a
Dockerfile included.
Subtask 2
Subtask 3
Subtask 4
❖ Create an AWS ECR repository and tag your Docker image accordingly. 
Deliverables: 
Link to the GitHub repository of the Node.js application. 
Dockerfile is used to create the Docker image. 
Screenshots or logs showing the successful setup of AWS CLI and
authentication. 
Screenshots or logs demonstrating the Docker image being tagged and pushed
to AWS ECR. 
Configuration details of the ECS Task Definition. 
Evidence of the running application, such as a public endpoint. 
Subtask 5
❖ Push the tagged Docker image to your AWS ECR repository.
Subtask 6
❖ Set up an AWS ECS cluster and configure a Task Definition that
references your image in ECR. 
Subtask 7
❖ Run the Task Definition on AWS Fargate and ensure the Node.js
application is deployed successfully. 
213


***

## Page 214

DAY 83
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
Project 7: Deploying a Portfolio App on AWS S3 using
GitHub Actions 
Shubham Londhe
Part XII: Project 7: Deploying a Portfolio App on AWS S3...(Day 83)
Project Overview:
Project Objective: 
Skills to be Showcased: 
This project aims to demonstrate how to automate the deployment of a
static portfolio website to Amazon S3 using GitHub Actions for continuous
integration and continuous deployment (CI/CD). GitHub Actions provides the
tools needed to automate all your software workflows, now with world-class
CI/CD. You will configure a workflow that builds and deploys your portfolio
directly to an S3 bucket configured for static website hosting whenever
changes are pushed to the repository. 
Understand CI/CD pipelines with GitHub Actions. 
Learn to automate the deployment of a static website to AWS S3. 
Gain practical experience with GitHub Actions and AWS services. 
GitHub Actions for CI/CD 
AWS S3 for static website hosting 
YAML scripting for workflow creation 
AWS CLI for S3 synchronization 
214


***

## Page 215

Shubham Londhe
Part XII: Project 7: Deploying a Portfolio App on AWS S3...(Day 83)
Task 1: Automate the deployment of a static portfolio
application to AWS S3 using GitHub Actions. 
❖ Set up the AWS CLI and configure AWS credentials securely within the 
GitHub repository secrets. 
❖ Create a GitHub Actions workflow in the repository using YAML scripting. 
Tasks/Exercises: 
Subtask 1 
❖ Source a static portfolio application from GitHub with a ready-to-
deploy codebase. 
Subtask 2
Subtask 3
Subtask 4
❖ Define steps in the GitHub Actions workflow to install dependencies,
build the project (if necessary), and sync the build directory with the
AWS S3 bucket. 
Deliverables: 
A working static portfolio website hosted on AWS S3. 
A GitHub Actions workflow file (.github/workflows/main.yml) that details the
steps for building and deploying the app. 
Screenshots or logs demonstrating a successful build and deployment process
on GitHub Actions. 
Public URL of the S3 bucket where the portfolio app is hosted. 
215


***

## Page 216

DAY 84
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
Project 8: Deploying a React Application on AWS Elastic
Beanstalk using GitHub Actions 
Shubham Londhe
Part XII: Project 8: Deploying a React Application...(Day 84)
Project Overview:
Project Objective: 
Skills to be Showcased: 
Deploying a React application to AWS Elastic Beanstalk using GitHub
Actions involves setting up a CI/CD pipeline that automatically builds and
deploys your application to AWS whenever changes are made to the
codebase. AWS Elastic Beanstalk simplifies the deployment and scaling of
applications, while GitHub Actions automates the workflow process. 
Set up a CI/CD pipeline using GitHub Actions. 
Learn to deploy a React application using AWS Elastic Beanstalk. 
Gain hands-on experience with GitHub repository integration for deployment
processes. 
GitHub Actions for CI/CD automation. 
AWS Elastic Beanstalk for application deployment and management. 
React application build and deployment processes. 
YAML scripting for GitHub Actions workflow. 
216


***

## Page 217

Shubham Londhe
Part XII: Project 8: Deploying a React Application...(Day 84)
Task 1: Deploy a React application to AWS Elastic Beanstalk
using GitHub Actions. 
❖ Configure a GitHub Actions workflow that automates the build and 
deployment process. 
❖ Set up and configure an AWS Elastic Beanstalk environment tailored for a 
React application. 
Tasks/Exercises: 
Subtask 1 
❖ Obtain the React application source code from a GitHub repository.  
Subtask 2
Subtask 3
Subtask 4
❖ Ensure the workflow includes steps to install dependencies, build the
React application, and deploy the build artifacts to AWS Elastic
Beanstalk. 
Deliverables: 
A live React application running on AWS Elastic Beanstalk. 
A GitHub Actions workflow file (.github/workflows/deploy.yml) that outlines the
CI/CD process. 
Evidence of successful build and deployment, such as screenshots or logs from
GitHub Actions. 
The URL to the deployed React application on AWS Elastic Beanstalk. 
RESOURCES
❖ Effortless Deployment of React App to AWS Elastic
Beanstalk 
❖
https://github.com/sitchatt/AWS_Elastic_BeanStalk_On_
EC2
217


***

## Page 218

DAY 85
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
Project 9: Deploying a Django Todo App on AWS EC2 with a
Kubeadm Kubernetes Cluster 
Shubham Londhe
Part XII: Project 9: Deploying a Django Todo App...(Day 85)
Project Overview:
Project Objective: 
Skills to be Showcased: 
This project will showcase how to deploy a Django Todo application on an
AWS EC2 instance using a Kubernetes cluster configured with Kubeadm.
Kubernetes offers auto-scaling and self-healing features that ensure the
application remains highly available and performs efficiently under varying
loads. 
Deploy a full-stack Django application on a Kubernetes cluster.
 Learn how to set up a Kubernetes cluster on AWS EC2 instances using
Kubeadm. 
Utilize Kubernetes' auto-scaling and self-healing to manage application
deployment. 
Kubernetes cluster creation and management with Kubeadm. 
Django application deployment on a Kubernetes cluster.
 AWS EC2 instance configuration and management. 
Understanding of Kubernetes Deployment and Service objects. 
218


***

## Page 219

Shubham Londhe
Part XII: Project 9: Deploying a Django Todo App...(Day 85)
Task 1: Deploy a Django Full Stack application to a Kubernetes
cluster on AWS EC2. 
❖ Create and apply Kubernetes Deployment and Service configurations to
manage the application deployment in the cluster. 
❖ Use a provided script to set up a Kubernetes cluster using Kubeadm on AWS
EC2 instances. 
Tasks/Exercises: 
Subtask 1 
❖ Clone a Django Full Stack application from a GitHub repository. 
Subtask 2
Subtask 3
Deliverables: 
A functioning Django Todo application running on a Kubernetes cluster hosted
on AWS EC2. 
A Kubernetes Deployment configuration file (deployment.yaml) that outlines the
desired state of the application. 
A Kubernetes Service configuration file (service.yaml) that defines how to
expose the application to the internet or internal network. 
Screenshots or logs that verify the application is running and accessible. 
RESOURCES
❖ Effortless Deployment of React App to AWS Elastic
Beanstalk
219


***

## Page 220

DAY 86
❖ Project Overview.
❖ Project Objective.
❖ Skills to be Showcased. 
❖ Tasks for Today. 
❖ Deliverables.
Project 10: Mounting an AWS S3 Bucket on Amazon EC2 Linux
Instance Using S3FS
Shubham Londhe
Part XII: Project 10: Mounting an AWS S3 Bucket...(Day 86)
Project Overview:
Project Objective: 
Skills to be Showcased: 
This project focuses on integrating AWS services to mount an S3 bucket on
an EC2 Linux instance using S3FS, a FUSE-based file system. By mounting S3
buckets, they can be accessed as if they were local directories, enabling
easy file operations and integration with applications requiring local storage. 
Understand and implement S3 bucket mounting on an EC2 Linux instance.
Learn to manage AWS IAM users and policies.
 Gain experience using AWS CLI for resource management. 
AWS S3 and EC2 instance management.
 IAM user and policy creation.
 Utilization of S3FS to mount S3 buckets on Linux. 
Command-line proficiency with AWS CLI. 
220


***

## Page 221

Shubham Londhe
Part XII: Project 10: Mounting an AWS S3 Bucket...(Day 86)
Task 1: Successfully mount an AWS S3 bucket on an Amazon EC2
Linux instance. 
❖ Mount an S3 bucket to a local directory on the EC2 instance and perform
file operations to validate the setup. 
❖ Install and configure S3FS on an EC2 Linux instance. 
Tasks/Exercises: 
Subtask 1 
❖ Create an IAM user with the necessary permissions to access S3
resources. 
Subtask 2
Subtask 3
Deliverables: 
An EC2 Linux instance with a mounted S3 bucket that can be interacted with
like a local file system. 
IAM user and policy configurations that enable secure access to the S3 bucket. 
Evidence of file operations such as creating, listing, and modifying files in the
mounted S3 bucket. 
RESOURCES
❖ Project 10— DevOps (Implementation) 
❖ Things u can use Official AWS documentation on
IAM users and policies. 
❖ S3FS GitHub repository and documentation. 
❖ Tutorials on AWS CLI usage for interacting with
AWS services. 
SHARE YOUR INSIGHTS
221


***

## Page 222

DAY 87
❖ Project Overview.
❖ Pre-requisites.
❖ Task Breakdown. 
❖ Deliverables. 
❖ Validation of Task Completion.
❖ Document Your Progress
❖ Preparation for Future Projects
❖ Conclusion
Final Project: Implementing a Comprehensive CI/CD
Pipeline with Advanced Security Scanning
Shubham Londhe
Part XII: Final Project: Implementing a Comprehensive...(Day 87)
Project Overview:
Pre-requisites:
Task Breakdown:
Your final challenge involves setting up a sophisticated CI/CD pipeline using
Jenkins on an AWS EC2 instance. This pipeline will include steps for code
analysis, security scanning, building a Docker image, and deploying the
application. You'll use tools like SonarQube for code quality checks, OWASP
for dependency scanning, and Trivy for container image scanning, ensuring
that your pipeline not only automates deployment but also maintains high
standards of code quality and security.
An AWS EC2 instance (t2.large).
Docker, Jenkins, and Trivy were installed on the EC2 instance.
1.  Setup Environment:
Launch an AWS EC2 instance with the t2.large size.
Install Docker, Jenkins, and Trivy on the instance.
2. Configure Jenkins:
Access the Jenkins UI and complete the initial setup.
Install necessary plugins: OWASP, Docker, SonarQube, and SonarQube Quality
Gates.
222


***

## Page 223

Shubham Londhe
Part XII: Final Project: Implementing a Comprehensive...(Day 87)
3. Integrations:
Integrate OWASP and SonarQube with Jenkins for automated code and
dependency analysis.
4. Create Jenkins Pipeline:
Set up a new pipeline job in Jenkins and link it to the GitHub project:
https://github.com/LondheShubham153/node-todo-cicd.git
Write a Jenkins pipeline script with stages for:
Code Checkout
SonarQube Code Analysis
SonarQube Quality Gates Check
OWASP Dependency Check
Code Build
Trivy Image Scan (using commands for container scanning)
Image Push to DockerHub
Code Deployment
Deliverables:
Additional Resources:
Validation of Task Completion:
A fully functional Jenkins pipeline that executes each stage successfully.
Screenshots or a detailed description of each pipeline stage, especially
highlighting the security analysis parts.
Evidence of the deployed application (e.g., screenshots, logs, or a URL).
Trivy Installation and Implementation:
https://github.com/DevMadhup/Trivy_Installation_and_implementation
Jenkins Pipeline Documentation for syntax and stage configurations.
Docker, SonarQube, and OWASP integration guides with Jenkins.
Confirmation that the pipeline runs successfully from start to finish.
Proof that each security analysis tool is correctly integrated and running as
part of the pipeline.
The final application is deployed and accessible.
223


***

## Page 224

Shubham Londhe
Part XII: Final Project: Implementing a Comprehensive...(Day 87)
Document Your Progress:
Preparation for Future Projects:
Conclusion:
Keep detailed notes or a journal of the setup process for each tool and the
pipeline creation.
Document any challenges and how you overcame them, particularly with the
integration of the security tools.
Consider creating a tutorial or a guide based on your experience.
Reflect on how you can improve or expand this pipeline. Consider adding more
stages or integrating additional tools.
Think about how you would scale this setup for larger projects or teams.
Completing this project will solidify your understanding of CI/CD pipelines,
especially with a focus on security and code quality. It demonstrates your
ability to integrate various tools and platforms to create a robust, automated
workflow for software deployment. This project is not only a significant
achievement in your learning journey but also a valuable asset in your
professional portfolio.
❖ Let's plan the remaining three days to ensure a
comprehensive wrap-up of your learning journey. From
the next page you’ll get a structured approach for
the final stretch:
NOTE
224


***

## Page 225

DAY 88
❖ Objective.
❖ Tasks.
❖ Outcome. 
❖ Objective.
❖ Tasks.
❖ Outcome. 
Advanced Monitoring and Logging & Cost Optimization and
Performance Tuning
Shubham Londhe
Part XII: Advanced Monitoring and Logging & Cost...(Day 88)
Objective:
Outcome:
Implement advanced monitoring and logging for your deployed applications.
Gain hands-on experience in application monitoring and logging, crucial for
maintaining and troubleshooting production environments.
Tasks/Exercises: 
❖ Integrate a monitoring tool like Prometheus or Grafana with your Node.js
application.
❖ Set up centralized logging using tools like ELK stack (Elasticsearch,
Logstash, Kibana) or AWS CloudWatch if you're working within the AWS ecosystem.
❖ Document how to analyze logs and metrics for troubleshooting and performance
tuning.
225


***

## Page 226

Shubham Londhe
Part XII: Advanced Monitoring and Logging & Cost...(Day 88)
Objective:
Learn about cloud cost optimization and performance tuning.
Tasks/Exercises: 
❖ Research and implement cost optimization strategies for AWS services used in
your projects (like EC2, S3, ECS).
❖ Perform basic performance tuning for your Node.js application.
❖ Explore tools and practices for efficient resource utilization.
Outcome:
Understand how to manage cloud costs effectively while ensuring optimal
application performance.
226


***

## Page 227

DAY 89
❖ Objective.
❖ Tasks.
❖ Outcome. 
Disaster Recovery and High Availability
Shubham Londhe
Part XII: Disaster Recovery and High Availability (Day 89)
Objective:
Outcome:
Establish a basic disaster recovery plan and ensure high availability for your
application.
Learn the fundamentals of disaster recovery and high availability in cloud
environments.
Tasks/Exercises: 
❖ Create a strategy for data backup and recovery for your Node.js application.
❖ Set up a high availability configuration (could be as simple as an auto-
scaling setup in AWS).
❖ Document the steps and rationale for your choices.
227


***

## Page 228

DAY 90
❖ Objective.
❖ Tasks.
❖ Outcome. 
Project Showcase and Reflection
Shubham Londhe
Part XII: Project Showcase and Reflection(Day 90)
Objective:
Outcome:
Consolidate your learning and projects into a portfolio; reflect on your
journey.
A well-documented portfolio showcasing your skills and a reflective
understanding of your learning journey.
Tasks/Exercises: 
❖ Compile a portfolio of your projects, complete with documentation, code
repositories, and deployment links.
❖ Write a reflective piece on your learning journey, the challenges faced, and
how you overcame them.
❖ Share your projects and reflections on professional networks like LinkedIn or
GitHub.
❖ These activities are designed to provide a
rounded experience, ensuring you have not only the
technical skills but also an understanding of
practical aspects like cost management, disaster
recovery, and real-world application performance.
NOTE
228


***

## Page 229

END NOTE: EMBRACING THE JOURNEY AHEAD
LOOKING FORWARD
Remember, the end of this book is not
the end of learning. The tech world is
perpetually evolving, and staying
current will require continuous learning
and adaptation. Embrace the journey with
an open mind and a keen spirit.
As we close the pages of this transformative journey, it's important to reflect
not just on the skills acquired but also on the path we've traversed. You've
embarked on a remarkable journey, exploring the vast landscape of DevOps,
cloud computing, containerization, and continuous integration and
deployment. Through each project and challenge, you've built a robust
foundation that prepares you for the dynamic and evolving world of
technology.
Continuous Growth: Keep expanding your skills, exploring new
technologies, and staying abreast of industry trends.
Community Involvement: Engage with professional communities,
contribute to open-source projects, and share your knowledge. The tech
community thrives on collaboration and shared learning.
Professional Application: Apply your skills in professional settings
confidently. Whether you're starting a new career, enhancing your
current role, or consulting, your newfound skills are a significant asset.
229
FINAL THOUGHTS
You started this book with a goal to learn, and you've achieved that
wonderfully. But more importantly, you've equipped yourself with the
mindset of a lifelong learner and problem-solver. As you venture forth,
take these learnings as a guide, not just in technical tasks but as
principles for professional growth and personal achievement.


***

## Page 230

CONGRATULATIONS!
230
As you turn the final page of this book, remember that the true essence
of knowledge lies in its application and sharing. Best of luck on your
continued journey in the ever-expanding universe of technology!
You've not just finished a book; you've
set the stage for the next chapter of
your career. Here's to many more
successes and a fulfilling journey in
the world of technology.


***

## Page 231

Meet Shubham Londhe
Engage with your community! 
Post updates, ask questions, and
share your progress using the
#90DaysOfDevOps hashtag. 
And most importantly, take a moment to
reflect on your learning journey after the
intense practice. 
Shubham Londhe is a YouTuber, and an experienced
Software Engineer and Technical Trainer, passionate
about DevOps and development, whose vision is to
transform everyone's career into IT, irrespective of their
background.
Editor & Designer - Md Shoaib
Content Researcher - Prajwal Deshpande


***

# Career and Community

This section turns theory into interview-ready proof. Most DevOps interviews do not stop at definitions. They eventually ask what you have built, what you have automated, what broke, and how you handled it.

## 1. Build A Real End-To-End Project

The strongest portfolio project is not a single tool demo. It should show a delivery chain:

1. Source code in GitHub or GitLab
2. CI pipeline for build, lint, test, and image creation
3. Container image pushed to a registry
4. Infrastructure provisioned with Terraform
5. Application deployed to Kubernetes
6. Monitoring and alerting with Prometheus and Grafana
7. Logging, rollback, and a short runbook

### Minimum Project Scope

- One small application such as a REST API or static web app
- One pipeline definition
- One Dockerfile
- One Kubernetes deployment path
- One Terraform stack
- One dashboard and one alert
- One documented failure scenario and recovery path

## 2. Portfolio Projects That Interviewers Respect (Senior/7 YOE Level)

Candidates with 7 YOE should not build simple "Hello World on Kubernetes" apps. Your projects must demonstrate scale, platform thinking, and business value.

### Project A: Platform Engineering (Internal Developer Platform)

Show:

- A basic IDP (using Backstage or a custom portal).
- Golden Path templates: A developer clicks a button, and it provisions a git repository, a CI/CD pipeline, and a dev/prod Kubernetes namespace automatically.
- Integrated security scanning (Trivy/SonarQube) enforced globally across pipelines.
- Measurable DORA metrics tracking.

### Project B: Enterprise Infrastructure as Code (IaC)

Show:

- Advanced Terraform/Bicep with strict modularity.
- A Hub-and-Spoke networking topology (or multi-region active-active setup).
- OPA (Open Policy Agent) or Checkov validating the Terraform plan before apply.
- State locking in an enterprise backend (S3/Blob Storage).
- Automated drift detection and reconciliation via GitOps (Flux/ArgoCD).

### Project C: FinOps and Resilience Drill

Show:

- Implementation of a Vertical Pod Autoscaler (VPA) and Cluster Autoscaler to optimize compute cost.
- A descheduler process that scales staging environments to zero at night to save costs.
- A Chaos Engineering drill (using Chaos Mesh or Litmus) isolating a Kubernetes node and proving the active services failover without user impact.
- An RCA document detailing the chaos experiment, mitigations, and MTTR.

## 3. Resume Guidance For Senior DevOps Roles

Your resume must shift from focusing on *tools* to focusing on *business value, architectural impact, and scale*.

### Strong Bullet Formula (Senior Level)

Use:

`Action/Leadership + Enterprise Scale + Tooling + Measurable Business/Cost Impact`

Examples:

- Architected a multi-region Active-Active Kubernetes deployment via ArgoCD, achieving a 99.99% availability SLAs and reducing RTO from 4 hours to 5 minutes during regional failovers.
- Built an Internal Developer Platform (IDP) with Backstage, reducing average developer onboarding time by 60% and standardizing CI/CD across 40+ engineering teams.
- Spearheaded a FinOps initiative using KubeCost and VPA, optimizing cloud resources and generating $250,000 in annualized AWS/Azure savings.
- Led the migration of 50 legacy monolithic services into a Zero-Trust Service Mesh (Istio), introducing mandatory mTLS and passing rigorous SOC2 compliance audits.

### What To Highlight

- Platform Engineering and Golden Paths
- Developer Velocity Metrics (DORA, SPACE)
- Cloud Cost Optimization (FinOps)
- Multi-Region / High Availability Architectures
- Technical Leadership, mentoring, and Blameless Post-Mortems
- Organization-wide Policy and Security Governance

### Common Resume Mistakes

- Listing generic tool names without context (e.g., "Used Kubernetes and Terraform").
- Focusing purely on building things, rather than the operational maintenance and scaling of those things.
- Ignoring business outcomes—every major bullet point should arguably have a number, percentage, or dollar amount attached to it.

## 4. LinkedIn And Public Profile

Your public profile should support your resume, not repeat it word for word.

- Add a clear headline: DevOps Engineer, SRE, Platform Engineer, Cloud DevOps
- Pin 2-3 meaningful projects
- Write short posts on lessons learned from incidents, automation, or Kubernetes labs
- Keep your GitHub profile active with clean README files and working examples

## 5. Mock Interview Preparation

Practice these categories out loud:

- Explain a CI/CD pipeline end to end
- Debug a failing Kubernetes deployment
- Compare Terraform and Ansible
- Walk through a cloud architecture for HA and security
- Describe an incident you handled

### How To Answer Technical Scenarios

1. Start with impact and scope.
2. Check recent changes.
3. Use metrics, logs, and events.
4. Name the exact commands you would run.
5. Give an immediate mitigation.
6. Close with the permanent fix and prevention step.

## 6. Communication During Interviews

Interviewers expect calm, structured thinking.

Good language:

- "I would verify whether this is isolated or system-wide."
- "I would check recent deploys before changing anything."
- "If users are impacted, I would prepare a rollback while I continue investigating."
- "My next step depends on whether the bottleneck is app, node, network, or database."

Avoid:

- Guessing a root cause too early
- Recommending destructive actions with no validation
- Talking only about tools and not about business impact

## 7. Community And Continuous Learning

Community involvement is not mandatory, but it helps you stay sharp and gives you stronger interview examples.

- Join DevOps, cloud, Kubernetes, or SRE communities
- Contribute bug fixes, docs, or examples to open-source projects
- Share short notes from labs or incidents
- Follow changelogs for major tools you use in production

## 8. Final Real-World Readiness Checklist

- I can explain at least one project end to end.
- I can discuss one failure I debugged and what I learned from it.
- I can describe one automation I built that saved time or reduced errors.
- I can speak clearly about reliability, rollback, and blast radius.
- I have resume bullets with measurable outcomes.
- I have at least one dashboard, one pipeline, and one infrastructure example I can discuss confidently.

***

## System Design Perspective

**DevOps Learning System Design**
- Progress through layers: OS fundamentals → networking → containers → orchestration → IaC → platform engineering. Each layer depends on the previous.
- Hands-on beats reading: build a real CI/CD pipeline for a side project; deploy to Kubernetes; write a Terraform module — theory without practice does not internalize.
- Capstone project architecture: a complete system that demonstrates end-to-end DevOps — GitHub repo → GitHub Actions CI → Docker build → ECR → Terraform EKS → ArgoCD → Prometheus/Grafana — covers every layer in one project.

**Career Readiness Design**
- T-shaped skill model: deep expertise in one area (Linux, K8s, or IaC) as the vertical; broad familiarity with all DevOps layers as the horizontal.
- Interview preparation: DORA metrics, incident war stories, system design answers, and one measurable automation win — these are the four pillars of a strong DevOps interview.
- Continuous learning system: subscribe to tool changelogs, set up a homelab or cloud sandbox for experimentation, participate in CNCF community channels.
