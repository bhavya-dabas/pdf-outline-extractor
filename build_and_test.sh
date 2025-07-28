#!/bin/bash

set -e

echo "🚀 Building PDF Outline Extractor Docker Image..."

# Build Docker image
docker build --platform linux/amd64 -t pdf-outline-extractor:latest . || {
    echo "❌ Docker build failed!"
    exit 1
}

echo "✅ Docker image built successfully!"

# Check if test files exist
if [ -d "test_input" ] && [ "$(ls -A test_input/*.pdf 2>/dev/null)" ]; then
    echo "🧪 Running test with provided PDF files..."
    
    # Clean previous output
    rm -rf test_output/*
    mkdir -p test_output
    
    # Run the container
    docker run --rm \
        -v $(pwd)/test_input:/app/input \
        -v $(pwd)/test_output:/app/output \
        --network none \
        pdf-outline-extractor:latest || {
        echo "❌ Test run failed!"
        exit 1
    }
    
    echo "✅ Test completed successfully!"
    echo "📁 Check test_output/ directory for results:"
    ls -la test_output/
    
    # Show sample output if available
    if [ -f "test_output/"*.json ]; then
        echo ""
        echo "📄 Sample output:"
        head -20 $(ls test_output/*.json | head -1)
    fi
else
    echo "⚠️  No PDF files found in test_input/ directory"
    echo "   Add some PDF files to test_input/ to run tests"
fi

echo ""
echo "🎉 Setup complete! Your PDF outline extractor is ready."
echo ""
echo "To use with your own PDFs:"
echo "1. Copy PDF files to input/ directory"
echo "2. Run: docker run --rm -v \$(pwd)/input:/app/input -v \$(pwd)/output:/app/output --network none pdf-outline-extractor:latest"
echo "3. Check output/ directory for JSON results"
