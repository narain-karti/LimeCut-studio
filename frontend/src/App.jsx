import { useEffect, useState } from 'react';
import { api } from './api';
import { GalleryModal } from './components/GalleryModal';
import { LimeFrame } from './components/LimeFrame';
import { GalleryPage } from './pages/GalleryPage';
import { HomePage } from './pages/HomePage';
import { PipelinePage } from './pages/PipelinePage';
import { StudioPage } from './pages/StudioPage';

export default function App() {
  const [route, setRoute] = useState('home');
  const [topicDraft, setTopicDraft] = useState('');
  const [health, setHealth] = useState(null);
  const [samples, setSamples] = useState([]);
  const [userVideos, setUserVideos] = useState([]);
  const [modalVideo, setModalVideo] = useState(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
    api.samples().then(setSamples).catch(() => {});
    api.videos().then(setUserVideos).catch(() => {});
  }, []);

  function handleNavigate(target) {
    setRoute(target);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function handleStartWithTopic(topic) {
    if (topic && topic.trim()) setTopicDraft(topic.trim());
    handleNavigate('studio');
  }

  async function handleDeleteVideo(id) {
    await api.deleteVideo(id);
    setUserVideos((prev) => prev.filter((v) => v.id !== id));
    setModalVideo(null);
  }

  return (
    <LimeFrame
      route={route}
      onNavigate={handleNavigate}
      statsCount={Math.max(3, samples.length + userVideos.length)}
    >
      {route === 'home' && (
        <HomePage
          health={health}
          samples={samples}
          onStartWithTopic={handleStartWithTopic}
          onNavigate={handleNavigate}
          onInspectVideo={setModalVideo}
        />
      )}

      <div className={route === 'studio' ? '' : 'hidden'}>
        <StudioPage
          initialTopic={topicDraft}
          health={health}
          onVideoCreated={(vid) => setUserVideos((prev) => [vid, ...prev])}
        />
      </div>

      {route === 'gallery' && (
        <GalleryPage
          samples={samples}
          userVideos={userVideos}
          onInspectVideo={setModalVideo}
          onGoStudio={() => handleNavigate('studio')}
        />
      )}

      {route === 'pipeline' && <PipelinePage health={health} showFaqFirst={false} />}
      {route === 'faq' && <PipelinePage health={health} showFaqFirst={true} />}

      <GalleryModal
        video={modalVideo}
        isUserRender={modalVideo ? userVideos.some((v) => v.id === modalVideo.id) : false}
        onClose={() => setModalVideo(null)}
        onDelete={handleDeleteVideo}
      />
    </LimeFrame>
  );
}
