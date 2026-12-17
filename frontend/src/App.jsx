import { useEffect, useState } from 'react';
import { api } from './api';
import { GalleryModal } from './components/GalleryModal';
import { LimeFrame } from './components/LimeFrame';
import { GalleryPage } from './pages/GalleryPage';
import { HomePage } from './pages/HomePage';
import { PipelinePage } from './pages/PipelinePage';
import { StudioPage } from './pages/StudioPage';

const VALID_ROUTES = new Set(['home', 'studio', 'gallery', 'pipeline', 'faq']);

function readRouteFromHash() {
  const clean = window.location.hash.replace(/^#\/?/, '').toLowerCase();
  return VALID_ROUTES.has(clean) ? clean : 'home';
}

export default function App() {
  const [route, setRoute] = useState(readRouteFromHash);
  const [topicDraft, setTopicDraft] = useState('');
  const [health, setHealth] = useState(null);
  const [samples, setSamples] = useState([]);
  const [userVideos, setUserVideos] = useState([]);
  const [modalVideo, setModalVideo] = useState(null);

  useEffect(() => {
    let active = true;
    let attempt = 0;

    async function loadInitial() {
      try {
        const [h, s, v] = await Promise.all([api.health(), api.samples(), api.videos()]);
        if (!active) return;
        setHealth(h);
        setSamples(s);
        setUserVideos(v);
      } catch {
        attempt += 1;
        if (active && attempt < 6) {
          setTimeout(loadInitial, 3000);
        }
      }
    }

    loadInitial();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const onHashChange = () => setRoute(readRouteFromHash());
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  function handleNavigate(target) {
    const next = VALID_ROUTES.has(target) ? target : 'home';
    setRoute(next);
    window.location.hash = `#/${next}`;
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
          samples={samples}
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
