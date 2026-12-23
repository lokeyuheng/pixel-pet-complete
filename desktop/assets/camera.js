export class Camera {
  constructor(canvas, report, send) {
    this.canvas = canvas;
    this.report = report;
    this.send = send;
    this.generation = 0;
    this.stop();
  }

  stop() {
    this.generation++;
    this.active = false;
    this.running = false;
    this.pending = false;
    this.hand = {gesture:'None', tracked:false, seenAt:0, events:[]};
    this.canvas.width = this.canvas.height = 0;
    this.canvas.dispatchEvent(new Event('resize'));
  }

  start() {
    this.stop();
    this.active = true;
    this.report('loading', 'Starting OpenCV and trained model…');
  }

  receive(data) {
    if (!this.active || data.generation !== this.generation) return;
    if (data.error) {
      this.stop();
      this.report('error', data.error);
      return;
    }
    const {preview,...result} = data;
    this.hand = {...result, seenAt:performance.now(), events:this.hand.events.concat(result.events)};
    const image = new Image();
    image.onload = () => {
      if (data.generation !== this.generation) return;
      if (this.canvas.width !== image.width || this.canvas.height !== image.height) {
        this.canvas.width = image.width;
        this.canvas.height = image.height;
        this.canvas.dispatchEvent(new Event('resize'));
      }
      this.canvas.getContext('2d').drawImage(image,0,0);
      this.pending = false;
      if (!this.running) {
        this.running = true;
        this.report('running','OpenCV and trained Random Forest ready');
      }
    };
    image.onerror = () => {
      if (data.generation !== this.generation) return;
      this.stop();
      this.report('error','Could not display the camera preview.');
    };
    image.src = 'data:image/jpeg;base64,'+preview;
  }

  sample() {
    if (this.active && !this.pending) {
      this.pending = true;
      this.send({kind:'recognize',generation:this.generation});
    }
    return this.hand;
  }
}
