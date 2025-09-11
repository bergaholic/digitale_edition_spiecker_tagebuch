document.addEventListener('DOMContentLoaded', function () {
    const timelineContainer = document.getElementById('timeline');

    if (timelineContainer && timelineData) {
        // Loop through the timeline data provided by the Python script
        timelineData.forEach(event => {
            // Create the main container for the timeline item
            const item = document.createElement('div');
            item.className = 'timeline-item';

            // Create a link that wraps the content
            const link = document.createElement('a');
            link.href = event.url;

            // Create the title element
            const title = document.createElement('h3');
            title.textContent = event.title;

            // Create the preview text element
            const preview = document.createElement('p');
            preview.textContent = event.preview;

            // Assemble the item
            link.appendChild(title);
            link.appendChild(preview);
            item.appendChild(link);
            
            // Add the completed item to the main timeline container
            timelineContainer.appendChild(item);
        });
    }
});