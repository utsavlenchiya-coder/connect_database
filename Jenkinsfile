pipeline {
    agent {
        label 'docker'
    }
    
    parameters {
        string(
            name: 'PYTHON_VERSION',
            defaultValue: '3.11',
            description: 'Python version to use'
        )
        string(
            name: 'GIT_BRANCH',
            defaultValue: 'dev',
            description: 'Git branch to build'
        )
        booleanParam(
            name: 'SKIP_TESTS',
            defaultValue: false,
            description: 'Skip testing stages'
        )
        booleanParam(
            name: 'RUN_DEPLOYMENT',
            defaultValue: true,
            description: 'Run deployment to Hetzner server'
        )
    }
    
    environment {
        GIT_USERNAME = credentials('GIT_USERNAME')
        GIT_PASSWORD = credentials('GIT_PASSWORD')
        SERVER_USER = credentials('INX-hetzner-user')
        SERVER_HOST = credentials('INX-hetzner-IP')
        SERVER_PASS = credentials('INX-hetzner-pass')
        
        PYTHON_VERSION = "${params.PYTHON_VERSION}"
        GIT_BRANCH = "${params.GIT_BRANCH}"
        PROJECT_DIR = "${WORKSPACE}"
        BACKEND_DIR = "${WORKSPACE}/backend"
        FRONTEND_DIR = "${WORKSPACE}/Frontend"
        
        GIT_COMMIT_SHORT = sh(returnStdout: true, script: "git rev-parse --short HEAD || echo 'unknown'").trim()
        BUILD_TIMESTAMP = sh(returnStdout: true, script: "date +%Y%m%d-%H%M%S").trim()
    }
    
    options {
        buildDiscarder(logRotator(numToKeepStr: '10', artifactNumToKeepStr: '5'))
        timestamps()
        timeout(time: 1, unit: 'HOURS')
    }
    
    stages {
        stage('Checkout & Setup') {
            steps {
                script {
                    echo "╔════════════════════════════════════════╗"
                    echo "║     CHECKOUT & SETUP                   ║"
                    echo "╚════════════════════════════════════════╝"
                    echo "Branch: ${GIT_BRANCH}"
                    echo "Build: #${BUILD_NUMBER}"
                    echo "Python Version: ${PYTHON_VERSION}"
                }
                
                git branch: "${GIT_BRANCH}",
                    url: 'https://gitlab.inexture.com/ai.inexture/testcase_generated.git',
                    credentialsId: 'gitlab-cred'
                
                sh '''
                    echo "Repository checked out successfully"
                    echo "Current directory: $(pwd)"
                    echo "Git commit: ${GIT_COMMIT_SHORT}"
                    ls -la
                '''
            }
        }
        stage('SonarQube Analysis') {
            steps {
                script {
                    echo "╔════════════════════════════════════════╗"
                    echo "║     SONARQUBE ANALYSIS                 ║"
                    echo "╚════════════════════════════════════════╝"
                    
                    def scannerHome = tool 'sonarqube-tool'
                    withSonarQubeEnv('inx-sonarqube') {
                        sh "${scannerHome}/bin/sonar-scanner"
                    }
                }
            }
        }
                
        stage('Install Dependencies') {
            when {
                expression { !params.SKIP_TESTS }
            }
            steps {
                script {
                    echo "╔════════════════════════════════════════╗"
                    echo "║     INSTALLING DEPENDENCIES            ║"
                    echo "╚════════════════════════════════════════╝"
                }
                
                sh '''
                    # Check if requirements.txt exists
                    if [ -f "requirements.txt" ]; then
                        echo "Found requirements.txt in root"
                        REQ_FILE="requirements.txt"
                    elif [ -f "backend/requirements.txt" ]; then
                        echo "Found requirements.txt in backend/"
                        REQ_FILE="backend/requirements.txt"
                    else
                        echo "ERROR: requirements.txt not found!"
                        exit 1
                    fi
                    
                    # Install system dependencies (required for python-magic)
                    echo "Installing system dependencies..."
                    
                    # Check if sudo is available
                    if command -v sudo >/dev/null 2>&1; then
                        echo "Using sudo to install system packages..."
                        sudo apt-get update -qq && sudo apt-get install -y libmagic1 libmagic-dev || echo "Warning: Could not install libmagic with sudo (will use fallback)"
                    else
                        echo "sudo not available, attempting to install without sudo..."
                        apt-get update -qq && apt-get install -y libmagic1 libmagic-dev || echo "Warning: Could not install libmagic (will use fallback)"
                    fi
                    
                    # Install dependencies
                    python3.11 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip
                    pip install -r "$REQ_FILE"
                    

                    
                    # Install testing and quality tools
                    pip install flake8 black pytest pytest-cov pylint
                    
                    echo "Dependencies installed successfully"
                    pip list | grep -E "flake8|black|pytest"
                '''
            }
        }
        
        stage('Code Quality Check') {
            when {
                expression { !params.SKIP_TESTS }
            }
            parallel {
                stage('Flake8 Linting') {
                    steps {
                        script {
                            echo "Running Flake8 linter..."
                        }
                        sh '''
                            . venv/bin/activate
                            
                            TARGET_DIR="${BACKEND_DIR:-$PROJECT_DIR}"
                            cd "$TARGET_DIR"
                            
                            echo "Linting directory: $(pwd)"
                            
                            flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics \
                                --exclude=venv,env,.git,__pycache__,.pytest_cache,*.egg-info || {
                                echo "CRITICAL: Found syntax errors or undefined names"
                                exit 1
                            }
                            
                            flake8 . --count --exit-zero \
                                --max-complexity=10 \
                                --max-line-length=127 \
                                --statistics \
                                --exclude=venv,env,.git,__pycache__,.pytest_cache,*.egg-info \
                                > flake8-report.txt || true
                            
                            cat flake8-report.txt
                            echo "Flake8 linting completed"
                        '''
                    }
                }
                
                stage('Black Formatting Check') {
                    steps {
                        script {
                            echo "Checking code formatting with Black..."
                        }
                        sh '''
                            . venv/bin/activate
                            
                            cd backend
                            
                            echo "Checking formatting in: $(pwd)"
                            
                            black --check --diff . \
                                --exclude="/(venv|env|.git|__pycache__|.pytest_cache|.*egg-info|tests)/" || {
                                echo "WARNING: Code formatting issues found"
                                echo "Run 'black .' in the backend directory to auto-format the code"
                                exit 0
                            }
                            
                            echo "Code formatting check passed"
                        '''
                    }
                }
            }
        }
        
        stage('Run Unit Tests') {
            when {
                expression { !params.SKIP_TESTS }
            }
            steps {
                script {
                    echo "╔════════════════════════════════════════╗"
                    echo "║     RUNNING UNIT TESTS                 ║"
                    echo "╚════════════════════════════════════════╝"
                }
                
                sh '''
                    . venv/bin/activate
                    
                    export PYTHONPATH="${PWD}:${PYTHONPATH}"
                    
                    echo "Running tests in: $(pwd)"
                    echo "PYTHONPATH: $PYTHONPATH"
                    
                    if [ -d "backend/tests" ]; then
                        echo "Running pytest with 85% coverage requirement..."
                        
                        if ! python3.11 -m pytest backend/tests/ --verbose --cov=backend --cov-report=xml --cov-report=html --cov-report=term-missing --junitxml=test-results.xml --tb=short --cov-fail-under=85; then
                            echo "ERROR: Tests failed or coverage below 85%!"
                            exit 1
                        fi
                        
                        echo "All tests passed with 85%+ coverage"
                    else
                        echo "WARNING: No tests found. Skipping test execution."
                        echo "Consider adding tests to improve code quality."
                    fi
                '''
            }
            post {
                always {
                    script {
                        if (fileExists('test-results.xml')) {
                            junit 'test-results.xml'
                        }
                        
                        if (fileExists('htmlcov/index.html')) {
                            publishHTML(target: [
                                allowMissing: true,
                                alwaysLinkToLastBuild: true,
                                keepAll: true,
                                reportDir: 'htmlcov',
                                reportFiles: 'index.html',
                                reportName: 'Coverage Report'
                            ])
                        }
                    }
                }
            }
        }
        
        
        stage('Deploy') {
            when {
                expression { params.RUN_DEPLOYMENT }
            }
            steps {
                script {
                    echo "╔════════════════════════════════════════╗"
                    echo "║     DEPLOYING TO HETZNER SERVER        ║"
                    echo "╚════════════════════════════════════════╝"
                    echo "Target: ${SERVER_HOST}"
                    echo "User: ${SERVER_USER}"
                }
                
                sh '''
                    # Test SSH connection
                    echo "Testing SSH connection..."
                    sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no "$SERVER_USER@$SERVER_HOST" "echo '✓ SSH connection successful'"

                    # Deploy
                    echo "Starting deployment..."
                    sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no "$SERVER_USER@$SERVER_HOST" "bash -s" << 'EOF'
                        set -e
                        
                        echo "════════════════════════════════════════"
                        echo "Deployment started at $(date)"
                        echo "════════════════════════════════════════"
                        
                        cd /home/inxportal/AI/connect_DB
                        echo "Current directory: $(pwd)"
                        
                        # Pull latest code
                        echo "Pulling latest code from ${GIT_BRANCH}..."
                        git pull origin ${GIT_BRANCH}
                        
                        # Deploy backend
                        cd /home/inxportal/AI/connect_DB/backend/Docker
                        echo "Navigated to backend directory: $(pwd)"
                        
                        echo "Stopping existing backend containers..."
                        sudo docker compose down && sleep 3
                        
                        echo "Building and starting backend containers..."
                        sudo docker compose up -d --build
                        
                        echo "Waiting for backend containers to be ready..."
                        sleep 5
                        
                        echo "Backend deployment status:"
                        sudo docker compose ps
                        
                        # Deploy frontend
                        cd /home/inxportal/AI/connect_DB/frontend
                        echo "Navigated to frontend directory: $(pwd)"
                        
                        echo "Stopping existing frontend containers..."
                        sudo docker compose down && sleep 3
                        
                        echo "Building and starting frontend containers..."
                        sudo docker compose up -d --build
                        
                        echo "Waiting for frontend containers to be ready..."
                        sleep 5
                        
                        echo "Frontend deployment status:"
                        sudo docker compose ps
                        
                        echo ""
                        echo "✓ Deployment completed successfully at $(date)"
EOF
                    
                    echo "════════════════════════════════════════"
                    echo "✓ Deployment completed successfully!"
                    echo "════════════════════════════════════════"
                '''
            }
        }
        
        stage('Post-Deployment Health Check') {
            when {
                expression { params.RUN_DEPLOYMENT }
            }
            steps {
                script {
                    echo "Running post-deployment health checks..."
                }
                
                sh '''
                    echo "Checking application health..."
                    sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no "$SERVER_USER@$SERVER_HOST" "bash -s" << 'EOF'
                        cd /home/inxportal/AI/connect_DB/backend/Docker
                        
                        echo "Backend Container Status:"
                        sudo docker compose ps
                        
                        echo ""
                        echo "Recent Backend Logs (last 10 lines):"
                        sudo docker logs testcase_generator_backend --tail 10
                        
                        cd /home/inxportal/AI/connect_DB/frontend
                        
                        echo ""
                        echo "Frontend Container Status:"
                        sudo docker compose ps
                        
                        echo ""
                        echo "Recent Frontend Logs (last 10 lines):"
                        sudo docker logs testcase_generator_frontend --tail 10 || echo "Frontend logs not available"
EOF
                    
                    echo "✓ Health check completed"
                '''
            }
        }
    }
    
    post {
        success {
            script {
                echo "╔════════════════════════════════════════╗"
                echo "║     PIPELINE COMPLETED SUCCESSFULLY    ║"
                echo "╚════════════════════════════════════════╝"
                echo "Build: #${BUILD_NUMBER}"
                echo "Branch: ${GIT_BRANCH}"
                echo "Commit: ${GIT_COMMIT_SHORT}"
                echo "Timestamp: ${BUILD_TIMESTAMP}"
            }
        }
        
        failure {
            script {
                echo "╔════════════════════════════════════════╗"
                echo "║     PIPELINE FAILED                    ║"
                echo "╚════════════════════════════════════════╝"
            }
            
            sh '''
                echo "Retrieving deployment logs..."
                sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no "$SERVER_USER@$SERVER_HOST" \
                    "sudo docker logs testcase_generator_backend --tail 50" || echo "Could not retrieve backend logs"
                sshpass -p "$SERVER_PASS" ssh -o StrictHostKeyChecking=no "$SERVER_USER@$SERVER_HOST" \
                    "sudo docker logs testcase_generator_frontend --tail 50" || echo "Could not retrieve frontend logs"
            '''
        }
        
        unstable {
            echo "Pipeline completed with warnings"
        }
        
        always {
            script {
                echo "Cleaning up workspace..."
                archiveArtifacts artifacts: '**/flake8-report.txt, **/test-results.xml, **/coverage.xml', 
                                 allowEmptyArchive: true
            }
        }
    }
}
