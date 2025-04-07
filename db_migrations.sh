#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to activate virtual environment
activate_venv() {
    if [ -d "venv" ]; then
        source venv/bin/activate
    else
        echo -e "${RED}Virtual environment not found. Please create it first.${NC}"
        exit 1
    fi
}

# Function to deactivate virtual environment
deactivate_venv() {
    deactivate
}

# Function to show help
show_help() {
    echo -e "${YELLOW}Usage:${NC}"
    echo "  ./db_migrations.sh [command]"
    echo
    echo -e "${YELLOW}Commands:${NC}"
    echo "  status      Check migration status"
    echo "  upgrade     Upgrade to latest migration"
    echo "  downgrade   Downgrade one migration"
    echo "  reset       Drop and recreate database"
    echo "  create      Create a new migration"
    echo "  help        Show this help message"
}

# Main script
case "$1" in
    "status")
        activate_venv
        echo -e "${GREEN}Checking migration status...${NC}"
        alembic current
        alembic history
        deactivate_venv
        ;;
    "upgrade")
        activate_venv
        echo -e "${GREEN}Upgrading to latest migration...${NC}"
        alembic upgrade head
        deactivate_venv
        ;;
    "downgrade")
        activate_venv
        echo -e "${YELLOW}Downgrading one migration...${NC}"
        alembic downgrade -1
        deactivate_venv
        ;;
    "reset")
        activate_venv
        echo -e "${RED}WARNING: This will drop and recreate the database. Are you sure? (y/N)${NC}"
        read -r response
        if [[ "$response" =~ ^[Yy]$ ]]; then
            echo -e "${GREEN}Dropping and recreating database...${NC}"
            PGPASSWORD=postgres psql -h localhost -p 5433 -U postgres -c "DROP DATABASE IF EXISTS lancerhub;"
            PGPASSWORD=postgres psql -h localhost -p 5433 -U postgres -c "CREATE DATABASE lancerhub;"
            echo -e "${GREEN}Running migrations...${NC}"
            alembic upgrade head
        else
            echo -e "${YELLOW}Operation cancelled.${NC}"
        fi
        deactivate_venv
        ;;
    "create")
        if [ -z "$2" ]; then
            echo -e "${RED}Please provide a migration name${NC}"
            echo "Usage: ./db_migrations.sh create \"migration name\""
            exit 1
        fi
        activate_venv
        echo -e "${GREEN}Creating new migration: $2${NC}"
        alembic revision -m "$2"
        deactivate_venv
        ;;
    "help"|"--help"|"-h"|"")
        show_help
        ;;
    *)
        echo -e "${RED}Unknown command: $1${NC}"
        show_help
        exit 1
        ;;
esac 